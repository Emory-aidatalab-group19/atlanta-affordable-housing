"""Regression tests for the current grid-only screening and tract ranking."""
import unittest
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import box
from build_integrated_map import screen_and_rank,attach_housing

class GridIntegrationTest(unittest.TestCase):
    def fixture(self):
        return pd.DataFrame({'grid_index':range(8),'siteline_score':[30,30,30,30,30,30,np.nan,30],
            'environmental_risk':[10,10,10,10,10,60,10,10], 'source_tier':[1,1,1,1,1,2,1,1],
            'environmental_flag_bits':[0,0,0,0,1,0,0,0],
            'housing_tract_geoid':['A','A','B','C','D','E','F','G'],
            'housing_need_score':[90,90,95,90,99,100,100,np.nan],
            'tract_name':['A','A','B','C','D','E','F','G'],'county':['Test']*8,'cell_area_sqkm':[.006]*8})
    def test_screens_cannot_be_offset_by_high_housing_need(self):
        f,a=screen_and_rank(self.fixture(),29,60)
        self.assertEqual(set(f.loc[f.priority_eligible,'grid_index']),{0,1,2,3})
        self.assertEqual(a.housing_tract_geoid.tolist(),['B','A','C'])
    def test_more_cells_do_not_raise_the_rank(self):
        f,a=screen_and_rank(self.fixture(),29,60)
        self.assertEqual(a.iloc[0].housing_tract_geoid,'B')
        self.assertEqual(a.iloc[0].eligible_grid_cells,1)
        self.assertEqual(a.iloc[1].eligible_grid_cells,2)
    def test_equal_scores_share_rank(self):
        f,a=screen_and_rank(self.fixture(),29,60)
        self.assertEqual(a.area_priority_rank.tolist(),[1,2,2])
    def test_missing_scores_not_zero_filled(self):
        f,a=screen_and_rank(self.fixture(),29,60)
        self.assertTrue(np.isnan(f.loc[f.grid_index.eq(7),'area_priority_rank'].iloc[0]))
        self.assertEqual(f.loc[f.grid_index.eq(7),'screen_status'].iloc[0],'housing_unavailable')
    def test_unscreened_cells_in_ranked_tract_remain_unranked(self):
        f=self.fixture();f.loc[4,'housing_tract_geoid']='B'
        f,a=screen_and_rank(f,29,60)
        self.assertFalse(f.loc[4,'priority_eligible']);self.assertTrue(np.isnan(f.loc[4,'area_priority_rank']))
    def test_spatial_boundary_tie_prefers_existing_source_key(self):
        t=gpd.GeoDataFrame({'geoid':['A','B'],'housing_need_score':[95.,50.],
            'tract_name':['A','B'],'county':['Test','Test']},geometry=[box(0,0,1,1),box(1,0,2,1)],crs=4326)
        f=pd.DataFrame({'grid_index':[0,1],'longitude':[1,3],'latitude':[.5,.5],'source_tract_geoid':['B','A']})
        j,amb=attach_housing(f,t)
        self.assertEqual(amb,1);self.assertEqual(j.iloc[0].housing_tract_geoid,'B')
        self.assertTrue(pd.isna(j.iloc[1].housing_tract_geoid))

if __name__=='__main__':unittest.main()
