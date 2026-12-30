"""Additional synthetic controls. No personal samples, no production fit as reference."""
import unittest
import numpy as np
from scipy.integrate import quad
from scipy.stats import norm,cauchy,weibull_min
from test_magnetic import job
from test_spectra import run
from peaklab.analysis import analyze,similarity
from peaklab.crystal import frame,rotate,young,epitaxy
from peaklab.reliability import lifetime


class Reference15(unittest.TestCase):
    def test_nmr_offset_and_overlap(self):
        x=np.arange(11,dtype=float)
        b=4e15
        z=similarity(job(x,b+x),job(x,x))
        self.assertAlmostEqual(z['pearson'],1,places=13)
        # Integral of (b+x)x on 0..10, divided by both L2 norms.
        self.assertAlmostEqual(z['cosine'],(5*b+100/3)/np.sqrt((b*b+10*b+100/3)*100/3),places=13)
        t=np.linspace(.125,9.875,69)
        z=similarity(job(x[::-1],(x+b)[::-1]),job(t,4-t))
        self.assertAlmostEqual(z['pearson'],-1,places=13)
        self.assertAlmostEqual(similarity(job(x,x*1e-305),job(x,x))['pearson'],1,places=13)

    def test_nmr_triangular_overlap(self):
        # Piecewise linear kinks at 2 and 3, different sampling grids.
        x=np.linspace(0,5,21)
        y=np.linspace(0,5,26)
        f=lambda t: 3-abs(t-2)
        g=lambda t: max(0,2-abs(t-3))
        def avg(h):
            return quad(h,0,5,points=[1,2,3])[0]/5
        u,v=avg(f),avg(g)
        cov=avg(lambda t:(f(t)-u)*(g(t)-v))
        ref=cov/np.sqrt(avg(lambda t:(f(t)-u)**2)*avg(lambda t:(g(t)-v)**2))
        z=similarity(job(x,4e15+2*f(x)),job(y,np.array([g(t) for t in y])))
        self.assertAlmostEqual(z['pearson'],ref,places=12)

    def test_cubic_xrd_two_orders(self):
        a,lam=4.2,1.24
        angles=2*np.degrees(np.arcsin(np.array([1,2])*lam/(2*a)))
        x=np.linspace(12,40,2501)
        y=7+2*norm.pdf(x,angles[0],.09)+norm.pdf(x,angles[1],.12)
        settings=[dict(position=pos,hkl=[i,0,0]) for i,pos in enumerate(angles,1)]
        peaks=analyze(job(x,y,'XRD',wavelength=lam,indices=settings,model='Gaussian'))['peaks']
        self.assertEqual(len(peaks),2)
        for p,ang,s in zip(peaks,angles,[.09,.12]):
            np.testing.assert_allclose([p['center'],p['fwhm'],p['a']],[ang,s*2*np.sqrt(2*np.log(2)),a],
                                       atol=2e-6,rtol=0)

    def test_mixed_raman_xps_area(self):
        x=np.linspace(511,551,1701)
        def density(t):
            n,c=norm(531,2/np.sqrt(8*np.log(2))),cauchy(531,1)
            return .65*n.pdf(t)/n.pdf(531)+.35*c.pdf(t)/c.pdf(531)
        y=density(x)
        area=quad(lambda t:density(531+t),-np.inf,np.inf)[0]
        peak=run(x[::-1],y[::-1],[531.2],2.5,.35)['results']['peaks'][0]
        self.assertAlmostEqual(peak['area'],area,places=6)

    def test_derivative_field_units(self):
        # Differentiate two opposite-sign Cauchy lines via complex step.
        h=1e-15
        for factor in (1.,.001):
            x=np.linspace(275,380,1201)*factor
            z=x+1j*h
            f=sum(a*(w*factor)**2/((z-c*factor)**2+(w*factor)**2)
                  for c,w,a in [(318,2,4),(344,3,-6)])
            peaks=run(x,f.imag/h,[317*factor,343*factor],4*factor,der=True)['results']['peaks']
            for p,(c,w,a) in zip(peaks,[(318,4,4),(344,6,-6)],strict=True):
                np.testing.assert_allclose([p['center']/factor,p['fwhm']/factor,p['absorption_amplitude']],
                                           [c,w,a],atol=1e-6,rtol=0)

    def test_45_degrees(self):
        c=np.diag([160.,160.,160.,35.,35.,35.])
        c[:3,:3]+=60
        r=frame([0,0,1],[1,1,0])
        np.testing.assert_allclose(r,[[2**-.5,2**-.5,0],[-2**-.5,2**-.5,0],[0,0,1]],atol=1e-13)
        rotated=rotate(c,r)
        # Closed form cubic stiffness at 45 degrees around z.
        np.testing.assert_allclose([rotated[0,0],rotated[0,1],rotated[5,5]],[175,105,80],atol=1e-10)
        s11=280/(160*340)
        s12=-60/(160*340)
        self.assertAlmostEqual(young(c,[1,1,0]),1/((s11+s12)/2+1/(4*35)),places=10)
        a=epitaxy([[1,1,0],[-1,1,0]],[[1.4,0,0],[0,1.4,0]])
        self.assertAlmostEqual(a['fx_pct'],100*(np.sqrt(2)/1.4-1))

    def test_weibull_interval_by_finite_differences(self):
        t=np.array([2.,3.,6.,10.,19.,21.,25.,27.,32.,37.,40.])
        data=[[x,int(x<=27)] for x in t]
        out=lifetime(data)
        r=out['results']
        p=np.log([r['shape'],r['scale']])
        def loss(v):
            a,b=np.exp(v)
            rv=weibull_min(a,scale=b)
            return -rv.logpdf(t[:8]).sum()-rv.logsf(t[8:]).sum()
        def quant(v):
            a,b=np.exp(v)
            return np.log(weibull_min.ppf(.1,a,scale=b))
        h=1e-4
        basis=h*np.eye(2)
        H=np.array([[(loss(p+i+j)-loss(p+i-j)-loss(p-i+j)+loss(p-i-j))/(4*h*h)
                    for j in basis] for i in basis])
        g=np.array([(quant(p+i)-quant(p-i))/(2*h) for i in basis])
        ref=np.exp(quant(p)+norm.ppf([.025,.975])*np.sqrt(g@np.linalg.solve(H,g)))
        np.testing.assert_allclose(out['uncertainty']['B10'],ref,rtol=3e-6)
