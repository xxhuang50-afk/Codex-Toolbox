"""Independent normalized densities, alternate optimizer and frozen acceptance tolerances."""
from pathlib import Path
from io import BytesIO, StringIO
import csv
import hashlib
import json
import numpy as np
from scipy.optimize import leastsq
from scipy.stats import norm, cauchy

PRESET=Path(__file__).with_name('xrd16_preset.json')
P=json.loads(PRESET.read_text('utf8'))


def peak(x,c,w,h,eta):
    std=w/(8*np.log(2))**.5
    return h*((1-eta)*norm.pdf(x,c,std)/norm.pdf(c,c,std)+eta*cauchy.pdf(x,c,w/2)/cauchy.pdf(c,c,w/2))


def signal(x,p):
    return p[0]+p[1]*(x-35.2)+peak(x,*p[2:6])+peak(x,*p[6:10])


def fixture():
    x=np.linspace(*P['grid_deg'])
    pars=[P['background_counts_at_35_2'],P['slope_counts_per_deg']]
    for a in P['peaks']:
        pars.extend(a[k] for k in ('center_deg','fwhm_deg','height_counts','eta'))
    i=np.arange(len(x))
    y=signal(x,pars)+.12*np.sin(.47*i)+.04*np.cos(1.31*i)
    buf=StringIO()
    np.savetxt(buf,np.c_[x,y],delimiter=',',header='two_theta_deg,counts',comments='',fmt='%.12f')
    return buf.getvalue().encode('ascii')


def audit(raw,table,r):
    if not __debug__:
        raise RuntimeError("run tests without -O")
    limits=P['tolerance']
    assert raw==fixture() and r['sha256']==hashlib.sha256(raw).hexdigest()
    fp=r['fit_parameters']
    assert r['datatype']=='XRD' and r['units']=='° / counts'
    assert fp['model']==P['settings']['model'] and fp['wavelength']==P['settings']['wavelength_A']
    assert fp['prominence']==P['settings']['prominence_pct']
    rows=list(csv.reader(StringIO(table.decode('utf-8-sig'))))
    assert rows[0]==['two_theta_deg','signal (counts)','fit (counts)','signal_minus_fit (counts)','window']
    assert all((line[2]=='')==(line[3]=='')==(line[4]=='') for line in rows[1:])
    a=np.genfromtxt(BytesIO(table),delimiter=',',skip_header=1)
    x,y,fit,diff,window=a.T
    np.testing.assert_array_equal(a[:,:2],np.loadtxt(BytesIO(raw),delimiter=',',skiprows=1))
    ok=np.isfinite(window)
    assert np.array_equal(ok,np.isfinite(diff)) and np.array_equal(ok,np.isfinite(fit))
    assert ok.sum()>=limits['min_fitted'] and np.unique(window[ok]).tolist()==[1.]
    assert np.all(np.diff(np.where(ok)[0])==1)
    residual=y[ok]-fit[ok]
    err=np.max(np.abs(residual-diff[ok]))
    rmse=np.linalg.norm(residual)/np.sqrt(len(residual))
    largest=max(abs(residual))
    assert rmse<limits['rmse_counts'] and largest<limits['max_abs_counts']
    assert err<limits['csv_arithmetic_counts']
    diag=r['results']['residual']
    np.testing.assert_allclose([diag['rmse'],diag['max_abs'],diag['n'],diag['total']],
                               [rmse,largest,len(residual),len(y)],rtol=0,atol=1e-10)
    # Independent LM in unscaled degree/count coordinates, using different initial values.
    ref,_,_,message,flag=leastsq(lambda p: signal(x[ok],p)-y[ok],
            [55.,6.,35.08,.18,890.,.32,35.47,.25,700.,.48],full_output=True,maxfev=2000)
    assert flag in (1,2,3,4),message
    ref_diff=np.max(np.abs(signal(x[ok],ref)-fit[ok]))
    assert ref_diff<=limits['max_ref_curve_counts']
    comparison=[]
    for i,(target,p) in enumerate(zip(P['peaks'],r['results']['peaks'],strict=True)):
        values=np.array([p['center'],p['fwhm'],p['height'],p['eta']])
        expected=np.array([target[k] for k in ('center_deg','fwhm_deg','height_counts','eta')])
        errors=abs(values-expected)
        assert all(e<=limits[k] for e,k in zip(errors,('center_deg','fwhm_deg','height_counts','eta')))
        alt=ref[2+i*4:6+i*4]
        assert max(abs(values[:2]-alt[:2]))<=limits['max_ref_center_fwhm_deg']
        comparison.append(dict(target=expected.tolist(),peaklab=values.tolist(),reference=alt.tolist(),
                               absolute_error=errors.tolist()))
    return dict(input_sha256=r['sha256'],columns=['2theta_deg','fwhm_deg','height_counts','eta'],
        peaks=comparison,window=diag['windows'],n=len(x),fitted=int(ok.sum()),rmse_counts=float(rmse),
        max_abs_counts=float(largest),max_ref_curve_counts=float(ref_diff),csv_error_counts=float(err),
        reference_background_at_35_2_and_slope=ref[:2].tolist(),preset_sha256=hashlib.sha256(PRESET.read_bytes()).hexdigest(),
        reference='Normalized SciPy densities + independent MINPACK LM fit over exported window')
