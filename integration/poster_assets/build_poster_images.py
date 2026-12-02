"""Export poster assets. Keep the current map pixels unchanged; redraw the county chart."""
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, FancyBboxPatch
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'housing_need' / 'analysis'))
import build_poster_figures as source
OUT = Path(__file__).resolve().parent
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':18,'pdf.fonttype':42,'text.color':'#172B41'})
frame, _ = source.load_inputs()
county = source.aggregate_counties(frame)
fig = plt.figure(figsize=(8,4.7))
fig.text(.02,.95,'Rent Burden by County',fontsize=22,weight='bold',color='#00356B')
fig.text(.02,.885,'ACS 2020-2024 | computable ratios only',fontsize=18)
fig.legend(handles=[Patch(color='#164E83',label='50%+'),Patch(color='#84ADD2',label='30% to <50%')],loc='upper center',bbox_to_anchor=(.57,.865),ncol=2,frameon=False,fontsize=18)
ax=fig.add_axes([.21,.12,.66,.61])
y=list(range(len(county)))
ax.barh(y,county.rent_burden_50_pct,color='#164E83',height=.95)
ax.barh(y,county.rent_burden_30_to_49_pct,left=county.rent_burden_50_pct,color='#84ADD2',height=.95)
for i,row in county.iterrows():
 ax.text(row.rent_burden_50_pct/2,i+.08,f'{row.rent_burden_50_pct:.1f}%',ha='center',va='center',color='white',fontsize=18)
 ax.text(row.rent_burden_30_pct+.8,i,f'{row.rent_burden_30_pct:.1f}%',ha='left',va='center',fontsize=18)
ax.set_yticks(y,county['county']);ax.invert_yaxis();ax.set_xlim(0,70)
ax.set_xticks([0,20,40,60],['0%','20%','40%','60%']);ax.tick_params(labelsize=18,length=0,pad=4)
ax.spines[['top','right','left']].set_visible(False)
fig.savefig(OUT/'county_rent_burden_poster.png',dpi=250,facecolor='white')
plt.close(fig)
# This raster is the exact map already used in the current poster.
map_image=Image.open(OUT/'housing_need_map_unchanged.png').convert('RGB')
chart=Image.open(OUT/'county_rent_burden_poster.png').convert('RGB')
assert map_image.width == chart.width == 2000
combined=Image.new('RGB',(2000,map_image.height+chart.height),'white')
combined.paste(map_image,(0,0));combined.paste(chart,(0,map_image.height))
assert combined.crop((0,0,2000,map_image.height)).tobytes()==map_image.tobytes()
combined.save(OUT/'housing_need_poster.png',dpi=(250,250))
# Build the project-wide introduction using its dedicated script.
import runpy
runpy.run_path(str(OUT/'build_introduction.py'), run_name='__main__')
county.to_csv(OUT/'county_rent_burden_data.csv',index=False)
print('Created housing_need_poster.png: 8 x 10.7 inches, 250 dpi; map pixels unchanged.')
print('Prepared the current introduction_poster image and PDF.')
