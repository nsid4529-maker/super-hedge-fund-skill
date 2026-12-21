"""Quant formulas against known values (cross-checked with qtmath, scikit-learn and statsmodels when they were written)."""
import math,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import quant as q
from book import np

class Quant(unittest.TestCase):
    def test_luck_benchmarks(self):
        self.assertAlmostEqual(q.expected_max_sharpe(50,.5),1.1382,places=4)  # best of 50 worthless strategies
        self.assertAlmostEqual(q.prob_false_win(20),.6415,places=4)
        self.assertAlmostEqual(q.psr(.1,100),.8395,places=4)
        self.assertAlmostEqual(q.min_track_record(.1),272.9,places=1)
        self.assertIsNone(q.min_track_record(-.1))
    def test_autocorrelation_lowers_the_sharpe_t(self):
        r=.01+.02*np.sin(np.arange(60)/3.)
        self.assertLess(q.sharpe_t(r),q.sharpe(r)*math.sqrt(60))
    def test_deflated_sharpe_falls_with_trials(self):
        r=np.random.default_rng(1).normal(.01,.03,120)
        self.assertGreater(q.dsr(r,2),q.dsr(r,20));self.assertGreater(q.dsr(r,20),q.dsr(r,200))
    def test_ols_recovers_alpha_and_beta(self):
        g=np.random.default_rng(1);x=g.normal(size=200);y=.01+.5*x+g.normal(0,.1,200);b,t,r2=q.ols_hac(y,x,4)
        # statsmodels OLS with cov_type='HAC', maxlags=4
        np.testing.assert_allclose(b,[.0012445783468739303,.5039756794484201],rtol=1e-9);np.testing.assert_allclose(t,[.2414299605108527,77.80910573047838],rtol=1e-9)
    def test_ledoit_wolf_matches_scikit_learn(self):
        x=np.random.default_rng(1).normal(size=(60,30));c,d=q.ledoit_wolf(x)
        self.assertAlmostEqual(d,.9816942499748968,places=10)  # scikit-learn ledoit_wolf;self.assertLess(q.condition_number(c),q.condition_number(np.cov(x,rowvar=False,ddof=0)))
        self.assertAlmostEqual(float(np.trace(c)),float(np.trace(np.cov(x,rowvar=False,ddof=0))),places=10)
    def test_drawdown_and_time_under_water(self):
        dd,under=q.drawdowns([.1,-.5,.2,.2,1.]);self.assertAlmostEqual(dd,-.5);self.assertEqual(under,3)
    def test_var_es(self):
        r=np.r_[np.full(90,.01),np.full(10,-.1)];v=q.var_es(r)
        self.assertAlmostEqual(v['var_hist'],.1,places=6);self.assertAlmostEqual(v['es_hist'],.1,places=6);self.assertGreater(v['var_cornish_fisher'],v['var_normal'])
    def test_kelly(self):
        self.assertAlmostEqual(q.kelly_leverage(.08,.03,.2),1.25)
        k=q.kelly_leverage(.08,.03,.2);self.assertGreater(q.growth_at(k,.08,.03,.2),q.growth_at(2*k,.08,.03,.2))
        self.assertAlmostEqual(q.growth_at(2*k,.08,.03,.2),.03,places=12)  # twice Kelly earns only cash
    def test_hmm_finds_the_rough_patch(self):
        g=np.random.default_rng(1);s=np.r_[g.normal(0,.01,400),g.normal(0,.04,200),g.normal(0,.01,400)];P,mu,sd,p=q.hmm2(s)
        self.assertGreater(sd[1],3*sd[0]);self.assertLess(p[300],.05);self.assertGreater(p[500],.95)
    def test_garch_on_clustered_volatility(self):
        g=np.random.default_rng(2);s=np.r_[g.normal(0,.01,400),g.normal(0,.04,200),g.normal(0,.01,400)];w,a,b,f=q.garch11(s)
        self.assertGreater(a+b,.9);self.assertGreater(f[550],2*f[300])

if __name__=='__main__':unittest.main()
