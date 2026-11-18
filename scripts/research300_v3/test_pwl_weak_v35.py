import unittest
import threading
from .run_pwl_weak_v35 import selected, replace_once, limit_model_turns


class PilotAuthorityTests(unittest.TestCase):
    def test_models_use_distinct_preregistered_scopes(self):
        reg={'rerunCaseIds':['PWL','ENV'], 'sampleCaseIds':['LOW','HIGH']}
        self.assertEqual(selected(reg,'gpt-6.1-sol'),['PWL','ENV'])
        for model in ('gpt-6-luna','gpt-5.6-luna'):
            self.assertEqual(selected(reg,model),['LOW','HIGH'])
        with self.assertRaises(AssertionError): selected(reg,'unregistered-model')
        with self.assertRaises(AssertionError): selected(reg,'gpt-6-luna','smoke')

    def test_smoke_is_a_disjoint_whole_case_partition(self):
        from .run_pwl_weak_v35 import SMOKE
        reg={'rerunCaseIds':sorted(SMOKE|{'OTHER'})}
        self.assertEqual(set(selected(reg,'gpt-6.1-sol','smoke')),SMOKE)
        self.assertEqual(selected(reg,'gpt-6.1-sol','remaining'),['OTHER'])

    def test_adapter_stops_when_frozen_guard_is_missing_or_ambiguous(self):
        self.assertEqual(replace_once('a guard b','guard','replacement'),'a replacement b')
        for source in ('guard guard','changed'):
            with self.assertRaises(AssertionError): replace_once(source,'guard','replacement')

    def test_fifth_model_waits_until_a_slot_is_released(self):
        class FakeBroker:
            def __init__(self):
                self.active=0;self.maximum=0;self.total=0;self.lock=threading.Lock();self.four=threading.Event()
            def open_turn(self,*_):
                with self.lock:
                    self.active+=1;self.total+=1;self.maximum=max(self.maximum,self.active)
                    if self.active==4:self.four.set()
            def close_turn(self,*_):
                with self.lock:self.active-=1
        broker=limit_model_turns(FakeBroker)();release=threading.Event()
        def run(i):
            broker.open_turn('case',i);release.wait();broker.close_turn('case',i)
        threads=[threading.Thread(target=run,args=(i,),daemon=True) for i in range(5)]
        for t in threads:t.start()
        try:
            self.assertTrue(broker.four.wait(2));self.assertEqual(broker.total,4)
        finally:
            release.set()
            for t in threads:t.join(2)
        self.assertEqual((broker.total,broker.maximum,broker.active),(5,4,0))
        self.assertFalse(any(t.is_alive() for t in threads))

    def test_failed_open_does_not_leak_a_model_slot(self):
        class FakeBroker:
            def open_turn(self,*_):raise ValueError('not issued')
        broker=limit_model_turns(FakeBroker)()
        done=threading.Event();errors=[]
        def run():
            try:
                for i in range(8):
                    with self.assertRaises(ValueError):broker.open_turn('case',i)
            except BaseException as error:errors.append(error)
            finally:done.set()
        threading.Thread(target=run,daemon=True).start()
        self.assertTrue(done.wait(2));self.assertEqual(errors,[])


if __name__ == '__main__': unittest.main()
