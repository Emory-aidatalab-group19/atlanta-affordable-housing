"""Integrate all Atlanta environmental grid cells with Housing Need, without site-reuse filters.

Apply existing SiteLine and environmental screens, then rank eligible tracts by the
unchanged ARC Housing Need score. Grid coverage does not establish buildability.
"""
from pathlib import Path
import argparse, hashlib, json, re, platform
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely import union_all
from shapely.geometry import box
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap,BoundaryNorm
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from matplotlib.text import Text

VERSION='city-grid-no-reuse-v3-canopy50'
CRS=5070

def require(condition,message):
    if not condition:raise ValueError(message)

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def write_json(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')

def embedded_object(html,name):
    match=re.search(r'\bconst\s+'+re.escape(name)+r'\s*=\s*',html)
    require(match is not None,f'Missing embedded JSON: {name}')
    return json.JSONDecoder().raw_decode(html[match.end():])[0]

def attach_housing(frame,tracts):
    """Validate grid-centre geography; resolve exact boundary ties without favouring scores."""
    points=gpd.GeoDataFrame(frame.copy(),geometry=gpd.points_from_xy(frame.longitude,frame.latitude),crs=4326)
    columns=['geoid','housing_need_score','tract_name','county','geometry']
    matched=gpd.sjoin(points,tracts[columns],how='left',predicate='intersects')
    counts=matched.groupby('grid_index').geoid.count()
    ambiguous=int(counts.gt(1).sum())
    matched['source_key_matches']=matched.source_tract_geoid.eq(matched.geoid)
    matched=matched.sort_values(['grid_index','source_key_matches','geoid'],ascending=[True,False,True],na_position='last')
    matched=matched.drop_duplicates('grid_index').drop(columns=['geometry','index_right'])
    matched=matched.rename(columns={'geoid':'housing_tract_geoid'})
    require(len(matched)==len(frame),'Grid join changed row count')
    matched['source_tract_differs']=matched.housing_tract_geoid.notna() & matched.source_tract_geoid.ne(matched.housing_tract_geoid)
    matched['housing_status']=np.where(matched.housing_tract_geoid.isna(),'no_spatial_match',np.where(matched.housing_need_score.isna(),'undefined_housing_score','available'))
    return matched,ambiguous

def screen_and_rank(frame,min_siteline,avoid_risk):
    """Keep original thresholds; missing values cannot become eligible or receive rank zero."""
    f=frame.copy()
    numeric=['siteline_score','environmental_risk','source_tier','environmental_flag_bits']
    known=f[numeric].notna().all(axis=1)
    f['passes_screen']=known & f.source_tier.isin([0,1]) & f.environmental_flag_bits.eq(0) & f.siteline_score.ge(min_siteline) & f.environmental_risk.lt(avoid_risk)
    f['priority_eligible']=f.passes_screen & f.housing_need_score.notna() & f.housing_tract_geoid.notna()
    f['screen_status']=np.select([~known,f.source_tier.eq(2)|f.environmental_risk.ge(avoid_risk),f.siteline_score.lt(min_siteline)|f.source_tier.eq(3),f.environmental_flag_bits.ne(0),f.priority_eligible,f.passes_screen],
       ['missing_screen_data','environmental_exclusion','low_siteline_score','environmental_flags','eligible','housing_unavailable'],default='other_source_exclusion')
    eligible=f[f.priority_eligible]
    a=eligible.groupby('housing_tract_geoid').agg(housing_need_score=('housing_need_score','first'),tract_name=('tract_name','first'),county=('county','first'),eligible_grid_cells=('grid_index','size'),eligible_grid_area_sqkm=('cell_area_sqkm','sum'))
    a['area_priority_rank']=a.housing_need_score.rank(method='min',ascending=False).astype(int)
    a=a.sort_values(['area_priority_rank','housing_tract_geoid']).reset_index()
    f=f.merge(a[['housing_tract_geoid','area_priority_rank']],on='housing_tract_geoid',how='left',validate='many_to_one')
    # An unscreened cell does not inherit eligibility merely because its tract is ranked.
    f.loc[~f.priority_eligible,'area_priority_rank']=np.nan
    f['chas_period']='2018-2022';f['acs_period']='2020-2024';f['integration_version']=VERSION
    require(a.housing_need_score.is_monotonic_decreasing,'Priority order incorrect')
    require(a.housing_tract_geoid.is_unique,'Duplicate ranked tract')
    require(f.loc[f.priority_eligible,'environmental_flag_bits'].eq(0).all(),'Flagged cell ranked')
    return f,a

def load(repo):
    hp=repo/'housing_need/outputs/housing_need/housing_need.geojson'
    ep=repo/'environmental_factors/index.html'
    d=embedded_object(ep.read_text(),'D')
    t=gpd.read_file(hp)
    require(t.geoid.is_unique and len(t)==1248,'Review Housing Need coverage')
    require(t.chas_period.eq('2018-2022').all() and t.acs_period.eq('2020-2024').all(),'Unexpected source periods')
    n=len(d['lat'])
    require(all(len(d[k])==n for k in ['lon','score','risk','cat','bits','fsev','hmi','can','heat','tract']),'Invalid grid array lengths')
    f=pd.DataFrame({'grid_index':np.arange(n),'latitude':d['lat'],'longitude':d['lon'],
         'source_tract_geoid':[d['tracts'][i] for i in d['tract']], 'source_tier':d['cat'],
         'siteline_score':d['score'],'environmental_risk':d['risk'],'environmental_flag_bits':d['bits'],
         'flood_severity':d['fsev'],'hazard_distance_miles':d['hmi'],'canopy_pct':d['can'],'surface_temperature_c':d['heat']})
    shapes=[box(x-d['dlon']/2,y-d['dlat']/2,x+d['dlon']/2,y+d['dlat']/2) for x,y in zip(d['lon'],d['lat'])]
    cells=gpd.GeoDataFrame({'grid_index':f.grid_index},geometry=shapes,crs=4326).to_crs(CRS)
    f['cell_area_sqkm']=cells.area/1e6
    f,ambiguous=attach_housing(f,t)
    f,a=screen_and_rank(f,float(d['lo']),float(d['avoidRisk']))
    cells=cells.merge(f,on='grid_index',validate='one_to_one')
    footprint=union_all(cells.geometry.to_numpy(),grid_size=1)
    return d,t,f,a,cells,footprint,ambiguous,[hp,ep]

def style():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':18,'pdf.fonttype':42,'text.color':'#172B41','figure.facecolor':'white','savefig.facecolor':'white'})

def save(fig,out,stem,map_ax=None):
    fig.canvas.draw();renderer=fig.canvas.get_renderer()
    hidden=set()
    if map_ax is not None:hidden=set(map_ax.xaxis.findobj(Text)+map_ax.yaxis.findobj(Text))
    for label in fig.findobj(Text):
        if label not in hidden and label.get_visible() and label.get_text().strip():
            require(label.get_fontsize()>=18,'Label below poster minimum font size')
            b=label.get_window_extent(renderer)
            require(b.x0>=-1 and b.x1<=fig.bbox.width+1,f'Label outside page: {label.get_text()}')
    for ext in ['png','pdf','svg']:
        path=out/f'{stem}.{ext}'
        fig.savefig(path,dpi=300,facecolor='white')
        if ext=='svg':
            path.write_text('\n'.join(line.rstrip() for line in path.read_text().splitlines())+'\n')
    plt.close(fig)

def map_figure(out,tracts,areas,cells,footprint):
    style();fig=plt.figure(figsize=(8,10.5))
    fig.text(.04,.965,'Housing Need + Environmental Screening',fontsize=22,weight='bold',color='#00356B')
    ax=fig.add_axes([.015,.29,.97,.65])
    cmap=ListedColormap(['#EFF3FF','#BDD7E7','#6BAED6','#3182BD','#08519C']);norm=BoundaryNorm([0,20,40,60,80,100],5)
    # All Housing Need remains visible, with no extra white tract boundary linework.
    clipped=gpd.clip(tracts.to_crs(CRS),footprint)
    clipped.plot(ax=ax,column='housing_need_score',cmap=cmap,norm=norm,edgecolor='none',missing_kwds={'color':'#BDBDBD'})
    cells[cells.source_tier.eq(2)].plot(ax=ax,color='#C63D39',edgecolor='none',rasterized=True)
    good=cells[cells.priority_eligible]
    # Uniform fine stippling represents qualifying source grid cells, not parcels or households.
    centres=good.geometry.centroid
    ax.scatter(centres.x,centres.y,s=1.7,c='#FFFF00',edgecolors='#6B3200',linewidths=.06,alpha=1.0,rasterized=True,zorder=5)
    for row in areas.head(3).itertuples():
        group=good[good.housing_tract_geoid.eq(row.housing_tract_geoid)]
        point=group.geometry.union_all().representative_point()
        ax.annotate(str(row.area_priority_rank),(point.x,point.y),xytext=(12,10),textcoords='offset points',ha='center',va='center',fontsize=18,weight='bold',color='#00356B',zorder=10,
                    bbox={'boxstyle':'circle,pad=.18','fc':'white','ec':'#00356B','lw':1.3},arrowprops={'arrowstyle':'-','color':'#00356B'})
    x0,y0,x1,y1=footprint.bounds;ax.set_xlim(x0-1600,x1+1600);ax.set_ylim(y0-1700,y1+900);ax.axis('off')
    north=gpd.GeoSeries(gpd.points_from_xy([-84.4,-84.4],[33.8,33.81]),crs=4326).to_crs(CRS)
    v=np.array([north.iloc[1].x-north.iloc[0].x,north.iloc[1].y-north.iloc[0].y]);v=v/np.linalg.norm(v)
    origin=np.array([x1-1700,y1-4800]);tip=origin+v*2500
    ax.annotate('N',xy=tip,xytext=origin,ha='center',fontsize=18,arrowprops={'arrowstyle':'-|>','color':'#172B41'})
    ax.plot([x0+800,x0+5800],[y0-700,y0-700],color='#172B41',lw=3)
    ax.text(x0+3300,y0-200,'5 km',ha='center',fontsize=18)
    ca=fig.add_axes([.12,.253,.76,.013]);cb=fig.colorbar(plt.cm.ScalarMappable(norm=norm,cmap=cmap),cax=ca,orientation='horizontal',ticks=[0,20,40,60,80,100]);cb.ax.tick_params(labelsize=18,length=2);cb.outline.set_visible(False)
    cb.set_label('Blue: Housing Need score (0-100)',fontsize=18,labelpad=6)
    fig.legend(handles=[Line2D([],[],color='none',marker='.',markersize=10,markerfacecolor='#FFFF00',markeredgecolor='#6B3200',label='Yellow dots: cells passing both screens'),Patch(color='#C63D39',label='Red: environmental exclusion'),Patch(color='#BDBDBD',label='Gray: Housing Need unavailable')],loc='center',bbox_to_anchor=(.5,.126),ncol=1,frameon=False,fontsize=18)
    key='Ranks: '+' | '.join(f'{r.area_priority_rank} '+r.tract_name.replace('Census ','') for r in areas.head(3).itertuples())
    fig.text(.5,.056,key,fontsize=18,ha='center')
    fig.text(.04,.018,'CHAS 2018-2022; ACS 2020-2024; environment Nov 2026.',fontsize=18)
    save(fig,out,'integrated_priority_map',ax)

def ranking_figure(out,areas):
    style();a=areas.head(8);fig=plt.figure(figsize=(8,5.7))
    fig.text(.04,.94,'Housing Need in Screened Areas',fontsize=22,weight='bold',color='#00356B')
    fig.text(.04,.864,f'Top eight of {len(areas)} eligible tracts | ARC-referenced scores',fontsize=18)
    ax=fig.add_axes([.33,.20,.55,.57]);ax.barh(range(len(a)),a.housing_need_score,color=['#00356B']*3+['#A9B7C8']*(len(a)-3),height=.66)
    ax.set_yticks(range(len(a)),[f'{r.area_priority_rank}  '+r.tract_name.replace('Census ','') for r in a.itertuples()]);ax.invert_yaxis();ax.set_xlim(0,100);ax.set_xticks([0,50,100]);ax.tick_params(labelsize=18,length=0,pad=5)
    for i,value in enumerate(a.housing_need_score):ax.text(value+.8,i,f'{value:.1f}',va='center',fontsize=18)
    ax.spines[['top','right','left']].set_visible(False)
    fig.text(.04,.07,'Existing SiteLine and environmental screens.',fontsize=18)
    fig.text(.04,.015,'Ranks are by tract score, not by the number of grid cells.',fontsize=18)
    save(fig,out,'priority_ranking_chart')

def build(repo,out):
    out.mkdir(parents=True,exist_ok=True)
    d,t,f,a,cells,footprint,ambiguous,source_paths=load(repo)
    f.to_csv(out/'integrated_grid.csv',index=False)
    f[f.priority_eligible].to_csv(out/'screened_grid.csv',index=False)
    a.to_csv(out/'priority_areas.csv',index=False)
    area_polygons=t.merge(a.drop(columns=['housing_need_score','tract_name','county']),left_on='geoid',right_on='housing_tract_geoid',how='inner',validate='one_to_one')
    area_polygons['geometry']=area_polygons.to_crs(CRS).intersection(footprint).to_crs(4326)
    area_polygons.to_file(out/'priority_areas.geojson',driver='GeoJSON',index=False)
    keep=['grid_index','housing_tract_geoid','housing_need_score','siteline_score','environmental_risk','environmental_flag_bits','area_priority_rank','geometry']
    cells[cells.priority_eligible][keep].to_crs(4326).to_file(out/'screened_grid.geojson',driver='GeoJSON',index=False)
    map_figure(out,t,a,cells,footprint);ranking_figure(out,a)
    report={'version':VERSION,'scope':'All source City of Atlanta environmental grid cells; no site-reuse, ownership, parcel-size or zoning filters.',
            'priority_rule':'Existing SiteLine score >= source city lower-quartile cutoff, no environmental flags or exclusions; then descending ARC Housing Need score across tracts with at least one eligible grid centre.',
            'source_dense_canopy_threshold_pct':float(d['canHigh']),'min_siteline_score':float(d['lo']),'source_exclusion_risk_threshold':float(d['avoidRisk']),
            'total_grid_cells':len(f),'passes_siteline_environment':int(f.passes_screen.sum()),'ranked_grid_cells':int(f.priority_eligible.sum()),'ranked_tracts':len(a),
            'environmental_exclusion_cells':int(f.source_tier.eq(2).sum()),'missing_housing_cells':int(f.housing_need_score.isna().sum()),
            'screened_but_missing_housing_cells':int((f.passes_screen&~f.priority_eligible).sum()),
            'spatially_unmatched_cells':int(f.housing_tract_geoid.isna().sum()),'boundary_tie_cells':ambiguous,
            'source_tract_differences':int(f.source_tract_differs.sum()),
            'eligible_cells_have_zero_flags':bool(f.loc[f.priority_eligible,'environmental_flag_bits'].eq(0).all()),
            'eligible_cells_have_no_source_exclusion':bool(f.loc[f.priority_eligible,'source_tier'].isin([0,1]).all()),
            'ranking_reference':'Existing 1,248-tract ARC distribution, not recalculated on city grid cells.',
            'top_areas':a.head(5).to_dict('records')}
    write_json(out/'validation_report.json',report)
    manifest={'version':VERSION,'sources':{str(p.relative_to(repo)):sha(p) for p in source_paths},
              'grid_payload_sha256':hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
              'script_sha256':sha(Path(__file__)),'python':platform.python_version(),'geopandas':gpd.__version__,
              'outputs':{p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file() and p.name!='manifest.json'}}
    require(all(sha(repo/p)==h for p,h in manifest['sources'].items()),'Source changed during build')
    write_json(out/'manifest.json',manifest);print(json.dumps(report,indent=2))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[2]);ap.add_argument('--output-dir',type=Path)
    args=ap.parse_args();repo=args.repo.resolve();build(repo,args.output_dir or repo/'integration/outputs')
