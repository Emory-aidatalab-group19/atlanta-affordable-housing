"""Meaningful spatial-assignment, eligibility and ranking regression tests."""
import unittest
import numpy as np
import geopandas as gpd
from shapely.geometry import box
from build_integrated_map import join_housing, decode_parcel

class IntegrationTest(unittest.TestCase):
    def fixtures(self):
        tracts=gpd.GeoDataFrame({'geoid':['A','B','C'], 'housing_need_score':[80.,40.,np.nan],
            'low_income_renters':[10,20,0], 'rent_burden_30_rate':[.5,.4,np.nan]},
            geometry=[box(0,0,100,100),box(100,0,200,100),box(200,0,300,100)],crs=5070).to_crs(4326)
        parcels=gpd.GeoDataFrame({'parcel_index':[0,1,2,3], 'parcel_id':['p0','p1','p2','p3'],
            'county':['Test']*4, 'source_tract_geoid':['B','A','C','A'],
            'on_source_shortlist':[True,True,True,False], 'source_tier':[1,0,1,1],
            'environmental_flag_bits':[0]*4, 'neighborhood':['Test']*4,'acres':[1.]*4},
            geometry=[box(60,10,110,20),box(10,30,20,40),box(220,10,230,20),box(30,30,40,40)],crs=5070).to_crs(4326)
        return parcels,tracts
    def test_largest_overlap_overrides_wrong_source_key(self):
        p,t=self.fixtures();j,r,a=join_housing(p,t)
        self.assertEqual(j.iloc[0].housing_tract_geoid,'A')
        self.assertAlmostEqual(j.iloc[0].tract_overlap_share,.8,places=5)
        self.assertTrue(j.iloc[0].source_tract_differs)
    def test_missing_is_not_imputed_and_nonshortlisted_is_not_ranked(self):
        p,t=self.fixtures();j,r,a=join_housing(p,t)
        self.assertEqual(set(r.parcel_id),{'p0','p1'})
        self.assertTrue(np.isnan(j.iloc[2].priority_rank))
        self.assertTrue(np.isnan(j.iloc[3].priority_rank))
    def test_equal_tract_scores_share_rank_and_area_count_is_not_duplicate(self):
        p,t=self.fixtures();j,r,a=join_housing(p,t)
        self.assertEqual(r.priority_rank.tolist(),[1.,1.])
        self.assertEqual(len(a),1)
        self.assertEqual(a.iloc[0].screened_parcels,2)
    def test_delta_ring_holes_follow_source_even_odd_fill(self):
        outer=[0,0,1000000,0,0,1000000,-1000000,0,0,-1000000]
        hole=[250000,250000,500000,0,0,500000,-500000,0,0,-500000]
        self.assertAlmostEqual(decode_parcel([outer,hole]).area,.75)

if __name__=='__main__':unittest.main()
