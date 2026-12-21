"""Tests for the fundamentals-gap additions: book options, diagnostics, data gates and run logging."""
import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import book,bond,dataqa,diagnostics as dg,runlog
from book import np,pd
from test_pods import panel

class BookOptions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=bond.prepare(panel());first=int(cls.d.month.min());cls.cash=pd.Series(.002,index=range(first,first+60))
        cls.start,cls.end=first+32,first+47;cls.base,_,_=book.simulate(cls.d,cls.cash,cls.start,cls.end)
    def run_with(self,**kw):
        return book.simulate(self.d,self.cash,self.start,self.end,config={**book.CONFIG,**kw})[0]
    def test_defaults_reproduce_the_frozen_pod(self):
        pd.testing.assert_frame_equal(self.run_with(vol_model='trailing',trade_fraction=1.,broker=None),self.base)
    def test_partial_trading_cuts_turnover(self):
        self.assertLess(self.run_with(trade_fraction=.5).turnover.mean(),self.base.turnover.mean())
    def test_broker_minimum_adds_cost_and_bites_harder_on_small_accounts(self):
        small=self.run_with(broker={'capital':10_000}).trading_cost.sum();big=self.run_with(broker={'capital':1_000_000}).trading_cost.sum()
        self.assertGreater(small,big);self.assertGreater(big,self.base.trading_cost.sum())
    def test_ewma_vol_reacts_faster(self):
        past=np.r_[np.full(20,.01)*np.tile([1,-1],10),np.full(4,.05)*np.array([1,-1,1,-1])]
        self.assertGreater(book.forecast_vol(past,{**book.CONFIG,'vol_model':'ewma'}),book.forecast_vol(past,book.CONFIG))

class Diagnostics(unittest.TestCase):
    def test_ic_finds_a_real_signal(self):
        g=np.random.default_rng(0);rows=[]
        for m in range(40):
            s=g.normal(size=100);rows.append(pd.DataFrame({'month':m,'name':range(100),'rank':s,'excess':np.nan}))
            if m:rows[-2]['excess']=0  # placeholder so columns exist
        d=pd.concat(rows,ignore_index=True)
        # outcome on row t+1 = score at t + noise
        prev=d[d.month<39].copy();d.loc[d.month>0,'excess']=prev['rank'].values*.1+g.normal(0,1,len(prev))
        ic=dg.information_coefficient(d);s=dg.ic_summary(ic,breadth=50,yearly_cost=.02)
        self.assertGreater(s['mean_ic'],.05);self.assertGreater(s['t'],3);self.assertIn('break_even_ic',s)
    def test_reality_check_separates_skill_from_noise(self):
        g=np.random.default_rng(1);noise=g.normal(0,.02,(120,10))
        self.assertGreater(dg.reality_check(noise,reps=500)['spa_p'],.05)
        skill=noise.copy();skill[:,3]+=.012
        r=dg.reality_check(skill,reps=500);self.assertLess(r['spa_p'],.05);self.assertEqual(r['best'],3)
    def test_pbo_is_high_for_pure_noise(self):
        r=dg.pbo(np.random.default_rng(2).normal(0,.02,(120,20)),groups=8);self.assertGreater(r['pbo'],.3);self.assertEqual(r['splits'],70)
    def test_factor_attribution_recovers_alpha_and_beta(self):
        g=np.random.default_rng(3);f=pd.DataFrame({'mkt':g.normal(.005,.04,240)});r=.002+.5*f.mkt+g.normal(0,.005,240)
        a=dg.factor_attribution(r,f);self.assertAlmostEqual(a['beta_mkt'],.5,delta=.05);self.assertAlmostEqual(a['alpha_a_year'],.024,delta=.01)
    def test_stop_check_and_momentum_scale(self):
        self.assertFalse(dg.stop_check(np.random.default_rng(4).normal(0,1,200))['stops_supported'])
        s=dg.momentum_scale(np.r_[np.full(12,.01),np.full(6,.1)*np.tile([1,-1],3)]);self.assertLess(s.iloc[-1],s.iloc[11])
    def test_capacity_falls_with_size(self):
        c=dg.capacity(np.random.default_rng(5).normal(.01,.03,60),.5,[1e4,1e7],5e7,.02,50,.001);self.assertGreater(c[0]['net_sharpe'],c[1]['net_sharpe'])

class DataAndLogs(unittest.TestCase):
    def test_html_saved_as_xlsx_is_caught(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'2020.xlsx';p.write_text('<!DOCTYPE html><html><head><title>Parked</title></head>'+' '*300)
            with self.assertRaises(dataqa.DataError):dataqa.check_file(p)
            ok=Path(t)/'x.parquet';ok.write_bytes(b'PAR1'+b'0'*400);self.assertTrue(dataqa.check_file(ok))
    def test_price_problems(self):
        p=pd.DataFrame({'A':np.linspace(10,12,40),'B':[10.]*40,'C':np.linspace(10,11,40)});p.loc[20,'C']=30
        issues=set(dataqa.check_prices(p).issue);self.assertIn('stale over 10 days',issues);self.assertIn('jump that reverses next day',issues)
    def test_reconcile_and_kill(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'trades.csv';runlog.log_targets(path,'2026-12-31',pd.Series({'AAA':.02,'BBB':-.01}),pd.Series({'AAA':100.,'BBB':50.}))
            log=pd.read_csv(path);log['fill_price']=[100.1,49.9];log['shares']=[10,10];log['commission']=[.35,.35]
            x,s=runlog.reconcile(log);self.assertAlmostEqual(x.slippage_bp.iloc[0],10.);self.assertAlmostEqual(x.slippage_bp.iloc[1],20.)
            m=runlog.manifest(t,{'a':1},[path]);self.assertIn('trades.csv',m['data'])
        self.assertTrue(runlog.kill_check([-.05]*4,.005,.03)['stop']);self.assertFalse(runlog.kill_check([.01,-.005,.01],.005,.03)['stop'])

if __name__=='__main__':unittest.main()
