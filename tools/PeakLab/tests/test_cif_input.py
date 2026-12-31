import base64,json,unittest
from peaklab.cif_input import read_cif,decode_interface
from peaklab.records import compute,digest
from test_record import source

SALT="""data_salt
_cell_length_a 5.640(2)
_cell_length_b 5.64
_cell_length_c 5.64
_cell_angle_alpha 90
_cell_angle_beta 90
_cell_angle_gamma 90
_space_group_name_H-M_alt 'F m -3 m'
loop_
_atom_site_label
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
_atom_site_occupancy
Na1 Na 0 0 0 1
Cl1 Cl 0.5 0.5 0.5 1
"""


def embedded(name,text=SALT):
    b=text.encode()
    return dict(name=name,raw=base64.b64encode(b).decode(),sha256=digest(b))


class OrderedCIF(unittest.TestCase):
    def test_rocksalt(self):
        cell,summary=read_cif('NaCl.cif',SALT.encode())
        self.assertEqual((summary['number'],summary['sites'],summary['atoms']),(225,2,8))
        # Independent integer parity enumeration of the two fcc sublattices.
        self.assertEqual({tuple(round(2*x)%2 for x in p):z for p,z in zip(cell.positions,cell.species)},
          {(i,j,k):(11 if (i+j+k)%2==0 else 17) for i in (0,1) for j in (0,1) for k in (0,1)})

    def test_sources(self):
        a=embedded('a.cif')
        b=embedded('b.cif',SALT.replace('5.640(2)','5.6').replace('5.64','5.6'))
        d=dict(film=dict(cif=a),substrate=dict(cif=b))
        r,_,_=compute(source('Crystal',json.dumps(d).encode()))
        self.assertAlmostEqual(r['results']['fx_pct'],100/140)
        self.assertEqual(r['results']['film']['symmetry']['number'],225)
        self.assertEqual(r['sources']['substrate']['sha256'],b['sha256'])
        self.assertNotIn(a['raw'],json.dumps(r))
        a['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'SHA-256'):
            decode_interface(json.dumps(d))

    def test_reject_ambiguous(self):
        for bad in [SALT+SALT.replace('data_salt','data_other'),SALT.replace('0.5 1','0.5 0.3'),
                    SALT.replace('0.5 1','0.5 ?'),SALT.replace('0.5 1','? 1'),
                    SALT.replace('F m -3 m','unknown'),SALT.replace('5.640(2)','6.1'),
                    SALT.replace("loop_","_space_group_IT_number 1\nloop_")]:
            with self.assertRaises(ValueError):
                read_cif('x.cif',bad.encode())
        with self.assertRaises(ValueError):
            decode_interface(json.dumps(dict(film=dict(cif=embedded("a"),cell=[1]*6))))

    def test_old_input_and_inversion(self):
        data=dict(cell=[3,4,5,77,83,110])
        q,s=decode_interface(json.dumps(dict(film=data,substrate=data)))
        self.assertFalse(s)
        self.assertEqual(q.film.cell[:3],(3,4,5))
        inv=SALT.replace("'F m -3 m'","'P -1'").replace('0.5 0.5 0.5','0.1 0.2 0.3')
        cell,summary=read_cif('inv.cif',inv.encode())
        self.assertEqual(summary['atoms'],3)
        from math import dist
        self.assertLess(min(dist(p,(.9,.8,.7)) for p in cell.positions),1e-14)
