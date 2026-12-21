"""Made-up bonds only: checks timing, selection, sizing and cost arithmetic."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import book,bond,equity,fundamentals,squeeze
from book import np,pd

def panel(months=48,bonds=240,seed=0):
    g=np.random.default_rng(seed);dates=pd.date_range('2018-01-31',periods=months,freq='ME');out=[]
    for i in range(bonds):
        hy=i%2;cs=np.full(months,(.04 if hy else .012)*g.uniform(.6,1.4))
        out.append(pd.DataFrame({'cusip':f'B{i:04}','issuer_cusip':f'I{i:04}','date':dates,'ret_type':'standard','ret_vw':cs/12+g.normal(0,.01,months),'tret':0.,'cs':cs,
            'md_dur':g.uniform(2,8),'tmat':8.,'fce_val':500_000.,'144a':0,'country':'USA','spc_rat':11 if hy else 1,'val_ipr':g.normal(size=months),'spd_rel':.004}))
    return pd.concat(out,ignore_index=True)

class Pods(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=panel();cls.d=bond.prepare(cls.raw);cls.first=int(cls.d.month.min());cls.cash=pd.Series(.002,index=range(cls.first,cls.first+60))
        cls.start,cls.end=cls.first+32,cls.first+47
        cls.frame,cls.books,cls.episodes=book.simulate(cls.d,cls.cash,cls.start,cls.end)
    def test_future_data_does_not_change_past_books(self):
        cut=self.start+5;raw=self.raw.copy();late=(raw.date.dt.year*12+raw.date.dt.month)>cut
        raw.loc[late,['ret_vw','val_ipr','cs']]=[.03,0.,.02]
        _,books,_=book.simulate(bond.prepare(raw),self.cash,self.start,self.end)
        for m in range(self.start-1,cut+1):pd.testing.assert_series_equal(books[m],self.books[m])
    def test_legs_match_on_duration_times_spread(self):
        for m,b in self.books.items():
            x=self.d[self.d.month==m].set_index('cusip').loc[b.index];self.assertAlmostEqual(float((b*x.md_dur*x.cs).sum()),0,places=10)
    def test_size_stays_inside_the_leg_cap(self):
        self.assertLessEqual(max(self.frame.long.max(),self.frame.short.max()),book.CONFIG['max_leg']+1e-12);self.assertGreater(self.frame.short.min(),0)
    def test_like_for_like_legs_need_little_rescaling(self):
        gap={}
        for match in (False,True):
            x=bond.prepare(self.raw,like_for_like=match);x=x[x['rank'].notna()];gap[match]=abs(np.log(x[x['rank']>.8].risk.mean()/x[x['rank']<=.2].risk.mean()))
        self.assertLess(gap[True],gap[False]/2)
    def test_return_adds_up(self):
        f=self.frame;np.testing.assert_allclose(f['return'],f.cash+f.position_pnl-f.trading_cost-f.borrow-f.financing,atol=1e-15)
        self.assertAlmostEqual(f.trading_cost.iloc[0],(f.long+f.short).iloc[0]*.002)
    def test_default_hits_the_holder(self):
        m=self.start+2;b=self.books[m];victim=b[b>0].index[0];raw=self.raw.copy()
        raw.loc[(raw.cusip==victim)&((raw.date.dt.year*12+raw.date.dt.month)==m+1),['ret_vw','ret_type']]=[-.6,'default_evnt']
        f,_,_=book.simulate(bond.prepare(raw),self.cash,self.start,self.end)
        old=self.d[(self.d.cusip==victim)&(self.d.month==m+1)].excess.iloc[0]
        self.assertAlmostEqual(f.position_pnl[m+1]-self.frame.position_pnl[m+1],b[victim]*(-.6-old))
    def test_drawdown_limits_halve_then_stop(self):
        raw=self.raw.copy();mon=raw.date.dt.year*12+raw.date.dt.month
        for k in range(3):
            m=self.start-1+k;_,books,_=book.simulate(bond.prepare(raw),self.cash,self.start,self.end);b=books[m]
            for side,r in [(b[b>0].index,-.08),(b[b<0].index,.08)]:raw.loc[(mon==m+1)&raw.cusip.isin(side),'ret_vw']=r
        f,_,_=book.simulate(bond.prepare(raw),self.cash,self.start,self.end)
        self.assertTrue(f.stopped.any());self.assertEqual(f.long[f.stopped].max(),0);self.assertTrue(((f.cut==.5)&~f.stopped).any() or (1-(1+f['return']).cumprod()).max()>.2)
    def test_one_bond_per_issuer_and_missing_history_is_not_traded(self):
        raw=self.raw.copy();raw.loc[raw.cusip=='B0001','issuer_cusip']='I0000';raw=raw.drop(raw[(raw.cusip=='B0002')].index[20])
        d=bond.prepare(raw);live=d[d['rank'].notna()];self.assertFalse(live.duplicated(['date','issuer_cusip']).any())
        gap=d[(d.cusip=='B0002')].month;missing=(set(range(self.first,self.first+48))-set(gap)).pop()
        self.assertTrue(d[(d.cusip=='B0002')&d.month.between(missing+1,missing+5)].mom.isna().all())
    def test_discipline_rules(self):
        m=self.start+2;b=self.books[m];victim=b[b>0].index[0];raw=self.raw.copy();mon=raw.date.dt.year*12+raw.date.dt.month
        raw.loc[(raw.cusip==victim)&(mon==m+1),'ret_vw']=-.3
        f,books,ep=book.simulate(bond.prepare(raw),self.cash,self.start,self.end,stop=.10)
        hit=ep[(ep.name==victim)&(ep.reason=='position stop')];self.assertEqual(list(hit.closed),[m+1])
        for k in range(m+1,m+1+book.RULES['bar_months']):self.assertNotIn(victim,books[k].index)
    def test_never_adds_to_a_loser_and_episode_pnl_adds_up(self):
        f,books,ep=book.simulate(self.d,self.cash,self.start,self.end,stop=.10)
        self.assertAlmostEqual(ep.pnl.sum(),(f.position_pnl-f.trading_cost).sum())
        excess=self.d.set_index(['name','month']).excess
        for m in range(self.start,self.end):
            new=books[m];old=books[m-1];net=f['return'][m]
            both=[x for x in new.index.intersection(old.index) if new[x]*old[x]>0 and old[x]*excess[(x,m)]<0 and (m-2 not in books or x not in books[m-2].index)]
            for x in both:self.assertLessEqual(abs(new[x]),abs(old[x]*(1+excess[(x,m)])/(1+net))+1e-12)
    def test_equity_signals_ignore_the_trade_day_and_the_future(self):
        g=np.random.default_rng(1);days=pd.bdate_range('2020-01-01',periods=420);market=g.normal(0,.01,420)
        px=pd.DataFrame({f'S{i}':100*np.cumprod(1+market*g.uniform(.5,1.5)+g.normal(0,.01,420)) for i in range(60)},index=days);px['SPY']=100*np.cumprod(1+market)
        rows=[(days[0],set(px.columns)-{'SPY','S0'})];cash=pd.Series(0.,index=range(2020*12,2023*12))
        a=equity.prepare(px,rows,cash);self.assertTrue(a[a.name=='S0']['rank'].isna().all())
        ends=px.groupby(px.index.to_period('M')).tail(1).index;t=ends[15];later=px.copy();later.loc[t:]*=g.uniform(.5,2,60+1)
        b=equity.prepare(later,rows,cash);k=t.year*12+t.month
        pd.testing.assert_series_equal(a[a.month==k].set_index('name')['rank'],b[b.month==k].set_index('name')['rank'])
    def test_accounts_use_only_what_was_filed(self):
        q=lambda tag,start,end,val,filed:(tag,pd.Timestamp(start),pd.Timestamp(end),val,pd.Timestamp(filed))
        x=pd.DataFrame([q('NetIncomeLoss','2020-01-01','2020-12-31',100.,'2021-02-10'),q('NetIncomeLoss','2020-01-01','2020-03-31',20.,'2020-05-01'),
            q('NetIncomeLoss','2021-01-01','2021-03-31',35.,'2021-05-01'),q('NetIncomeLoss','2020-01-01','2020-12-31',90.,'2021-06-01')],columns=['tag','start','end','val','filed'])
        x['days']=(x.end-x.start).dt.days+1;see=lambda day:fundamentals.known(x,pd.Timestamp(day)).get('income')
        self.assertIsNone(see('2021-02-10'));self.assertEqual(see('2021-02-11'),100);self.assertEqual(see('2021-05-03'),115);self.assertEqual(see('2021-06-02'),105);self.assertIsNone(see('2022-03-01'))
    def test_crowded_stocks_are_not_shorted_and_cost_more(self):
        d=self.d.copy();d['no_short']=d.name.str[-1].isin(list('02'));d['borrow_rate']=.10
        f,books,_=book.simulate(d,self.cash,self.start,self.end)
        held=[b for b in books.values() if len(b)];self.assertTrue(held)  # the extreme fee can trip the 20% stop later on
        for b in held:self.assertFalse([x for x in b[b<0].index if x[-1] in '02']);self.assertTrue([x for x in b[b>0].index if x[-1] in '02'])
        np.testing.assert_allclose(f.borrow,f.short*.10/12)
        x=squeeze.flags(pd.DataFrame({'short_of_float':[.05,.15,.25,.01,.01,np.nan],'days_to_cover':[2,2,2,9,2,np.nan],'float_fraction':[1,1,1,1,.3,np.nan]}))
        self.assertEqual(list(x.no_short),[False,True,True,True,True,False]);self.assertEqual(list(x.borrow_rate),[.005,.03,.10,.005,.005,.005])
    def test_overlay_adds_only_the_pods_profit_to_the_index(self):
        import overlay
        index=pd.Series(.01,index=range(self.first,self.first+60));f=self.frame
        np.testing.assert_allclose(overlay.combine(index,f),.01+f.position_pnl-f.trading_cost-f.borrow-f.financing,atol=1e-15)
        x=overlay.compare(index.loc[f.index]*0-.02,index);self.assertAlmostEqual(x['fund_max_fall'],.98**len(f)-1);self.assertEqual(x['months_ahead'],0);self.assertAlmostEqual(x['worst_gap_fall'],(.98/1.01)**len(f)-1)
if __name__=='__main__':unittest.main()
