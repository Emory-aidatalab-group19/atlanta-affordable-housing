"""Join existing project components and rank the original screened sites by Housing Need.

No cross-factor weighted score is invented. Source component files are read-only.
The City of Atlanta environmental grid defines the display coverage, not all ARC.
"""
from pathlib import Path
import argparse, hashlib, json, re, platform
from functools import reduce
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely import make_valid, union_all
from shapely.geometry import Polygon, box
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
import matplotlib.patheffects as effects

VERSION = 'screen-first-housing-need-v1'
CRS = 5070

def require(condition, message):
    if not condition:
        raise ValueError(message)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')

def embedded_object(html, name):
    match = re.search(r'\bconst\s+' + re.escape(name) + r'\s*=\s*', html)
    require(match is not None, f'Missing embedded object {name}')
    # Decode JSON only; never evaluate source JavaScript.
    return json.JSONDecoder().raw_decode(html[match.end():])[0]

def polygon_parts(geometry):
    if geometry.geom_type == 'Polygon':
        return [geometry]
    if hasattr(geometry, 'geoms'):
        return [p for g in geometry.geoms for p in polygon_parts(g)]
    return []

def decode_parcel(rings):
    shapes = []
    for encoded in rings:
        require(len(encoded) >= 6 and len(encoded) % 2 == 0, 'Invalid delta ring')
        x, y = encoded[:2]
        points = [(x / 1e6, y / 1e6)]
        for k in range(2, len(encoded), 2):
            x += encoded[k]
            y += encoded[k + 1]
            points.append((x / 1e6, y / 1e6))
        shapes.append(make_valid(Polygon(points)))
    # The source map uses even-odd filling. XOR preserves holes and disjoint parts.
    filled = reduce(lambda a, b: a.symmetric_difference(b), shapes)
    return union_all(polygon_parts(make_valid(filled)))

def inputs(repo):
    env = repo / 'environmental_factors'
    hp = repo / 'housing_need/outputs/housing_need/housing_need.geojson'
    source_html = env / 'index.html'
    text = source_html.read_text()
    grid, pdict = embedded_object(text, 'D'), embedded_object(text, 'PD')
    tracts = gpd.read_file(hp)
    require(tracts.geoid.is_unique, 'Duplicate Housing Need GEOIDs')
    require(len(tracts) == 1248, 'Review changed ARC tract coverage')
    require(tracts.chas_period.eq('2018-2022').all(), 'Unexpected CHAS period')
    require(tracts.acs_period.eq('2020-2024').all(), 'Unexpected ACS period')
    require(pdict['n'] == len(pdict['g']), 'Parcel array length mismatch')
    for key in ['pid','tract','tier','score','risk','bits','zg','co','st','acres','lat','lon']:
        require(len(pdict[key]) == pdict['n'], f'Parcel length mismatch: {key}')
    fields = {'parcel_id': pdict['pid'], 'source_tract_geoid': pdict['tract'],
              'source_tier': pdict['tier'], 'siteline_score': pdict['score'],
              'environmental_risk': pdict['risk'], 'environmental_flag_bits': pdict['bits'],
              'acres': pdict['acres'], 'floodway_share': pdict['fw'],
              'floodplain_share': pdict['sf'], 'hazard_distance_miles': pdict['hmi'],
              'canopy_pct': pdict['can'], 'surface_temperature_c': pdict['heat'],
              'source_reason': pdict['reason']}
    for name, key, lookup in [('county','co','coT'),('use_status','st','stT'),
                              ('zoning_group','zg','zgT'),('owner_type','own','ownT'),
                              ('neighborhood','nb','nbT')]:
        fields[name] = [pdict[lookup][v] for v in pdict[key]]
    parcels = gpd.GeoDataFrame(fields, geometry=[decode_parcel(r) for r in pdict['g']], crs=4326)
    parcels.insert(0, 'parcel_index', np.arange(len(parcels)))
    require(parcels.geometry.is_valid.all() and (~parcels.geometry.is_empty).all(), 'Invalid decoded polygons')
    require(~parcels.duplicated(['county','parcel_id']).any(), 'Duplicate parcel key')
    shortlist_path = env / 'parcel_shortlist.csv'
    shortlist = pd.read_csv(shortlist_path, dtype={'tract_geoid': str, 'parcel_id': str})
    require(~shortlist.duplicated(['county','parcel_id']).any(), 'Duplicate shortlist keys')
    require(shortlist.review_flag.fillna('').eq('').all(), 'Review-flagged parcel on shortlist')
    allowed = set(zip(shortlist.county, shortlist.parcel_id))
    parcels['on_source_shortlist'] = [(c, p) in allowed for c, p in zip(parcels.county, parcels.parcel_id)]
    require(parcels.on_source_shortlist.sum() == len(shortlist), 'Some shortlist keys are absent from full map')
    eligible = parcels[parcels.on_source_shortlist]
    require(eligible.source_tier.isin([0,1]).all(), 'Excluded or low-score site on shortlist')
    require(eligible.environmental_flag_bits.eq(0).all(), 'Mitigation flags on shortlist')
    require(eligible.zoning_group.isin(['multifamily zoning','multifamily (per approved plan)']).all(), 'Unexpected shortlist zoning')
    require(eligible.acres.ge(.25).all(), 'Shortlist site below source size cutoff')
    require(eligible.siteline_score.ge(grid['lo']).all(), 'Low SiteLine score on shortlist')
    paths = [source_html, shortlist_path, env/'parcel_review_list.csv', env/'parcel_public_land.csv', hp]
    return grid, parcels, tracts, paths

def join_housing(parcels, tracts):
    # Area assignment avoids inheriting a tract from a nearest scoring grid cell.
    pp = parcels.to_crs(CRS)
    tt = tracts[['geoid','housing_need_score','low_income_renters','rent_burden_30_rate','geometry']].to_crs(CRS)
    intersections = gpd.overlay(pp[['parcel_index','geometry']], tt, how='intersection', keep_geom_type=False)
    intersections['intersection_area_m2'] = intersections.area
    intersections = intersections[intersections.intersection_area_m2 > 0]
    intersections = intersections.sort_values(['parcel_index','intersection_area_m2','geoid'], ascending=[True,False,True])
    best = intersections.drop_duplicates('parcel_index').drop(columns='geometry')
    best = best.rename(columns={'geoid':'housing_tract_geoid'})
    best['tract_overlap_share'] = best.intersection_area_m2 / best.parcel_index.map(pp.set_index('parcel_index').area)
    joined = parcels.merge(best, on='parcel_index', how='left', validate='one_to_one')
    joined['source_tract_differs'] = joined.source_tract_geoid.ne(joined.housing_tract_geoid)
    joined['housing_status'] = np.where(joined.housing_tract_geoid.isna(), 'no_spatial_match',
                                      np.where(joined.housing_need_score.isna(), 'undefined_housing_score','available'))
    joined['priority_eligible'] = joined.on_source_shortlist & joined.housing_need_score.notna()
    joined['priority_rank'] = np.nan
    mask = joined.priority_eligible
    joined.loc[mask,'priority_rank'] = joined.loc[mask,'housing_need_score'].rank(method='min', ascending=False)
    joined['integration_version'] = VERSION
    require(joined.loc[mask,'housing_need_score'].between(0,100).all(), 'Out-of-range score')
    require(not joined.loc[mask,'source_tier'].isin([2,3,4]).any(), 'Invalid priority gate')
    require(joined.loc[mask,'environmental_flag_bits'].eq(0).all(), 'Priority site with environmental flags')
    ranked = joined[mask].sort_values(['priority_rank','housing_tract_geoid','county','parcel_id'])
    require(ranked.housing_need_score.is_monotonic_decreasing, 'Incorrect priority order')
    areas = ranked.groupby('housing_tract_geoid').agg(
        housing_need_score=('housing_need_score','first'),screened_parcels=('parcel_id','size'),
        source_acres=('acres','sum'),neighborhood_examples=('neighborhood',lambda x:'; '.join(sorted(set(x.dropna())-{''}))))
    areas['area_priority_rank'] = areas.housing_need_score.rank(method='min', ascending=False).astype(int)
    areas = areas.sort_values(['area_priority_rank','housing_tract_geoid']).reset_index()
    return joined, ranked, areas

def make_grid(grid, tracts):
    n = len(grid['lat'])
    require(all(len(grid[k]) == n for k in ['lon','cat','risk','score','tract']), 'Grid length mismatch')
    frame = pd.DataFrame({'grid_index': np.arange(n), 'latitude':grid['lat'],'longitude':grid['lon'],
                          'source_tier':grid['cat'],'environmental_risk':grid['risk'],
                          'siteline_score':grid['score'],'environmental_flag_bits':grid['bits'],
                          'source_tract_geoid':[grid['tracts'][i] if i is not None else None for i in grid['tract']]})
    # The grid table retains the source tract key as a diagnostic, not a parcel ranking input.
    lookup = tracts[['geoid','housing_need_score']].rename(columns={'geoid':'source_tract_geoid'})
    frame = frame.merge(lookup,on='source_tract_geoid',how='left',validate='many_to_one')
    shapes = [box(x-grid['dlon']/2,y-grid['dlat']/2,x+grid['dlon']/2,y+grid['dlat']/2)
              for x,y in zip(grid['lon'],grid['lat'])]
    cells = gpd.GeoDataFrame(frame, geometry=shapes, crs=4326).to_crs(CRS)
    # One-metre rounding removes sub-metre seams caused by six-decimal exported centres.
    footprint = union_all(cells.geometry.to_numpy(), grid_size=1)
    return frame, cells, footprint

def draw_map(out, tracts, cells, footprint, parcels, areas):
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':18,'pdf.fonttype':42,
                         'savefig.facecolor':'white','figure.facecolor':'white','text.color':'#172B41'})
    fig=plt.figure(figsize=(8,10.5))
    fig.text(.04,.965,'Priority Areas for Affordable Housing',fontsize=22,weight='bold',color='#00356B')
    fig.text(.04,.928,'Atlanta | existing screening + Housing Need ranking',fontsize=18)
    ax=fig.add_axes([.015,.255,.97,.64])
    cmap=ListedColormap(['#EFF3FF','#BDD7E7','#6BAED6','#3182BD','#08519C'])
    norm=BoundaryNorm([0,20,40,60,80,100],5)
    clipped=gpd.clip(tracts.to_crs(CRS), footprint)
    clipped.plot(column='housing_need_score',cmap=cmap,norm=norm,ax=ax,
                 linewidth=.25,edgecolor='white',missing_kwds={'color':'#BDBDBD'})
    # Exclusion cells are rasterized in PDF to keep exports small; the data stay numeric.
    blocked=cells[cells.source_tier.eq(2)]
    blocked.plot(ax=ax,facecolor='#B95E55',edgecolor='none',alpha=.85,rasterized=True)
    pp=parcels.to_crs(CRS)
    pp.boundary.plot(ax=ax,color='#8696A6',linewidth=.12,alpha=.4)
    sites=pp[pp.priority_eligible]
    sites.plot(ax=ax,facecolor='#F2A900',edgecolor='#332600',linewidth=.4)
    # Small parcels remain visible at poster scale. These points are not area symbols.
    centres=sites.geometry.representative_point()
    ax.scatter(centres.x,centres.y,s=13,c='#F2A900',edgecolors='#332600',linewidths=.3,zorder=5)
    # Number the top three tract areas, rather than selecting arbitrary individual parcels.
    for row in areas[areas.area_priority_rank.le(3)].itertuples():
        group=sites[sites.housing_tract_geoid.eq(row.housing_tract_geoid)]
        point=group.geometry.union_all().representative_point()
        ax.annotate(str(row.area_priority_rank),(point.x,point.y),xytext=(12,12),textcoords='offset points',
                    fontsize=18,weight='bold',color='#00356B',zorder=8,
                    bbox={'boxstyle':'circle,pad=.2','fc':'white','ec':'#00356B','lw':1.4},
                    arrowprops={'arrowstyle':'-','color':'#00356B'})
    xmin,ymin,xmax,ymax=footprint.bounds
    ax.set_xlim(xmin-1800,xmax+1800);ax.set_ylim(ymin-1300,ymax+1300);ax.set_axis_off()
    # True north at the centre of the study area in the projected map.
    north=gpd.GeoSeries(gpd.points_from_xy([-84.4,-84.4],[33.8,33.81]),crs=4326).to_crs(CRS)
    vec=np.array([north.iloc[1].x-north.iloc[0].x,north.iloc[1].y-north.iloc[0].y]);vec=vec/np.linalg.norm(vec)
    origin=np.array([xmax-1700,ymax-4200]);tip=origin+vec*2200
    ax.annotate('N',xy=tip,xytext=origin,ha='center',fontsize=18,
                arrowprops={'arrowstyle':'-|>','color':'#172B41','lw':1.5})
    sx,sy=xmin+1800,ymin+500
    ax.plot([sx,sx+5000],[sy,sy],color='#172B41',lw=3)
    ax.text(sx+2500,sy+350,'5 km',ha='center',fontsize=18,
            path_effects=[effects.withStroke(linewidth=3,foreground='white')])
    cbax=fig.add_axes([.10,.221,.80,.015])
    cb=fig.colorbar(plt.cm.ScalarMappable(norm=norm,cmap=cmap),cax=cbax,orientation='horizontal',ticks=[0,20,40,60,80,100])
    cb.ax.tick_params(labelsize=18,length=2);cb.outline.set_visible(False)
    cb.set_label('Tract Housing Need score | higher = greater need',fontsize=18,labelpad=5)
    fig.legend(handles=[Line2D([],[],marker='o',color='none',markerfacecolor='#F2A900',markeredgecolor='#332600',markersize=8,
                               label=f'Screened sites ({len(sites):,})'),
                        Patch(facecolor='#B95E55',label='Grid exclusion'),
                        Patch(facecolor='#BDBDBD',label='Housing score unavailable')],
               loc='center',bbox_to_anchor=(.5,.132),ncol=2,fontsize=18,frameon=False)
    top_labels = '; '.join(f'{int(r.area_priority_rank)} {r.neighborhood_examples}' for r in areas.head(3).itertuples())
    fig.text(.04,.086,top_labels + '.',fontsize=18)
    fig.text(.04,.052,'Housing: CHAS 2018-2022 + ACS 2020-2024.',fontsize=18)
    fig.text(.04,.018,'Environment/parcels: team map, Nov 2026. Screening only.',fontsize=18)
    from matplotlib.text import Text
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    hidden_axis_text = set(ax.xaxis.findobj(Text) + ax.yaxis.findobj(Text))
    for label in fig.findobj(Text):
        if label not in hidden_axis_text and label.get_visible() and label.get_text().strip():
            require(label.get_fontsize() >= 18, 'Poster label smaller than 18 pt')
            bbox = label.get_window_extent(renderer)
            require(bbox.x0 >= -1 and bbox.x1 <= fig.bbox.width + 1, f'Text outside horizontal page bounds: {label.get_text()}')
    for extension in ['png','pdf','svg']:
        fig.savefig(out/f'integrated_priority_map.{extension}',dpi=300,facecolor='white')
    plt.close(fig)

def build(repo, out):
    out.mkdir(parents=True,exist_ok=True)
    grid, parcels, tracts, sources=inputs(repo)
    joined,ranked,areas=join_housing(parcels,tracts)
    table,cells,footprint=make_grid(grid,tracts)
    joined.drop(columns='geometry').to_csv(out/'integrated_parcels.csv',index=False)
    ranked.drop(columns='geometry').to_csv(out/'ranked_screened_sites.csv',index=False)
    areas.to_csv(out/'priority_areas.csv',index=False)
    table.to_csv(out/'integrated_grid.csv',index=False)
    for frame,name in [(joined,'integrated_parcels.geojson'),(ranked,'ranked_screened_sites.geojson')]:
        frame.to_file(out/name,driver='GeoJSON',index=False)
    draw_map(out,tracts,cells,footprint,joined,areas)
    report={'integration_version':VERSION,'priority_rule':'Preserve original parcel shortlist; rank by largest-overlap tract Housing Need score, descending; ties share rank.',
            'priority_rule_approved':True,'map_scope':'City of Atlanta source environmental grid footprint, not all ARC',
            'arc_tracts':len(tracts),'environmental_grid_cells':len(cells),'source_candidate_parcels':len(parcels),
            'source_screened_sites':int(joined.on_source_shortlist.sum()),'ranked_sites':len(ranked),
            'ranked_tract_areas':len(areas),'source_shortlist_missing_housing':int((joined.on_source_shortlist & ~joined.priority_eligible).sum()),
            'unmatched_spatial_tracts':int(joined.housing_tract_geoid.isna().sum()),
            'undefined_housing_scores_all_candidates':int(joined.housing_need_score.isna().sum()),
            'changed_source_tract_assignments':int(joined.source_tract_differs.sum()),
            'changed_shortlist_tract_assignments':int((joined.on_source_shortlist & joined.source_tract_differs).sum()),
            'largest_overlap_below_half':int(joined.tract_overlap_share.lt(.5).sum()),
            'shortlist_largest_overlap_below_half':int((joined.on_source_shortlist & joined.tract_overlap_share.lt(.5)).sum()),
            'shortlist_retained_exactly':len(ranked)==int(joined.on_source_shortlist.sum()),
            'no_priority_environmental_exclusions':bool(~ranked.source_tier.isin([2,3,4]).any()),
            'no_priority_mitigation_flags':bool(ranked.environmental_flag_bits.eq(0).all()),
            'ties':'Competition ranks; equal tract scores do not get an arbitrary owner or parcel preference.',
            'top_areas':areas.head(5).to_dict('records')}
    write_json(out/'validation_report.json',report)
    manifest={'version':VERSION,'sources':{str(p.relative_to(repo)):digest(p) for p in sources},
              'script_sha256':digest(Path(__file__)),'python':platform.python_version(),
              'geopandas':gpd.__version__,'pandas':pd.__version__,
              'outputs':{p.name:digest(p) for p in sorted(out.iterdir()) if p.is_file() and p.name!='manifest.json'}}
    # Verify that reading and joining never modified either component's original inputs.
    require(all(digest(repo/p)==sha for p,sha in manifest['sources'].items()),'Source file changed during build')
    write_json(out/'manifest.json',manifest)
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[2])
    ap.add_argument('--output-dir',type=Path)
    args=ap.parse_args();repo=args.repo.resolve()
    build(repo,args.output_dir or repo/'integration/outputs')
