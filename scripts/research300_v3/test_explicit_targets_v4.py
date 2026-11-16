import tempfile,unittest,json
from pathlib import Path
from .explicit_targets_v4 import select,address
from .point_targets_v4 import choose
from .audit_selection_coverage_v4 import audit

class LiteralTargets(unittest.TestCase):
 def setUp(self):
  nodes=[dict(x=x,y=y,z=z) for z in [0,3,6] for x in [0,5,10] for y in [0,4,8]];edges=[]
  for n in nodes:
   if n['z']<6:edges.append({'type':'column','points':[n,{**n,'z':n['z']+3}]})
   if n['z']>0 and n['x']<10:edges.append({'type':'beam','points':[n,{**n,'x':n['x']+5}]})
  self.g={'nodes':nodes,'elements':edges,'text':'','gridAxes':{}}
 def test_floor_and_named_exception(self):
  v=select(self.g,'Assign material M and section C to all columns at Level 1 excluding the Level 1 column at gridlines 2/B.')
  self.assertEqual(len(v),8);self.assertNotIn(((5,4,0),(5,4,3)),v)
 def test_floor_and_extra_member(self):
  self.assertEqual(len(select(self.g,'Assign material M and section C to all columns at Level 2 and the Level 1 column at gridlines 2/B.')),10)
 def test_corner_edge_interior_are_disjoint(self):
  groups=[set(select(self.g,s)) for s in ['Assign section C to corner columns.','Assign section E to edge columns excluding corner columns.','Assign section I to interior columns.']]
  self.assertEqual([len(s) for s in groups],[8,8,2]);self.assertFalse(groups[0]&groups[1]);self.assertFalse(groups[1]&groups[2])
 def test_outer_beams_do_not_include_interior_beams(self):
  v=select(self.g,'Apply wz = -5 kN/m to outer X-direction beams.')
  self.assertEqual(len(v),8);self.assertTrue(all(a[1] in [0,8] for a,b in v))
 def test_coordinate_range_and_grid_address(self):
  self.assertEqual(len(select(self.g,'Apply wz = -5 kN/m to beams within X = 0–5 m, Y = 4 m, Z = 6 m.')),1)
  self.assertEqual(choose(self.g,'the intersection of gridlines 2/B at Level 2'),[(5,4,6)])
 def test_public_inventory_rejects_an_unparsed_instruction(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);f=p/'public';f.mkdir();(f/'engineering-brief.md').write_text('Apply a load to the roof node nearest X = 2 m.');(p/'manifest.json').write_text(json.dumps({'cases':[{'id':'fixture','turns':[{'id':'t1','public':'public'}]}]}));parsed=p/'parse.json';parsed.write_text(json.dumps({'publicOnly':True,'privateFilesRead':0,'rows':[{'caseId':'fixture','clauses':[]}]}))
   r=audit(p,[parsed]);self.assertFalse(r['passed']);self.assertEqual(r['hitCount'],1)
if __name__=='__main__':unittest.main()
