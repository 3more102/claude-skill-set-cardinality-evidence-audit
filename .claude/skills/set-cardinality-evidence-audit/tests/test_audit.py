import copy
import importlib.util
import itertools
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/audit.py"
spec = importlib.util.spec_from_file_location("audit", SCRIPT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
FIELDS = ("union_count","intersection_count","a_only_count","b_only_count","symmetric_difference_count")


def independent_counts(a,b):
    # List scanning, not set operators; exact equality of each supplied string.
    membership = [any(x == y for y in b) for x in a]
    left = sum(not present for present in membership)
    right = sum(not any(x == y for y in a) for x in b)
    both = sum(membership)
    return dict(zip(FIELDS,(len(a)+right,both,left,right,left+right)))


def expected_report(a,b,claims):
    counts=independent_counts(a,b)
    checks={}
    for k in FIELDS:
        checks[k]={"status":"REVIEW","expected":counts[k]}
        if k in claims:
            checks[k].update(status="PASS" if claims[k]==counts[k] else "FAIL",claim=claims[k])
    statuses=[x["status"] for x in checks.values()]
    status="FAIL" if "FAIL" in statuses else "REVIEW" if "REVIEW" in statuses else "PASS"
    return {"status":status,"identity":"literal Unicode equality",
            "set_a_count":len(a),"set_b_count":len(b),"checks":checks}


def document(a,b,claims=None):
    return {"schema_version":1,"set_a":a,"set_b":b,
            "claims":independent_counts(a,b) if claims is None else claims}


class TestAudit(unittest.TestCase):
    def run_raw(self,raw):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"evidence.json"
            p.write_bytes(raw)
            proc=subprocess.run([sys.executable,str(SCRIPT),str(p)],capture_output=True,check=False,timeout=4)
            self.assertEqual(p.read_bytes(),raw)
            self.assertEqual(list(Path(td).iterdir()),[p])
            self.assertEqual(proc.stderr,b"")
            return proc.returncode,json.loads(proc.stdout),proc.stdout

    def test_examples_replay(self):
        for name,code,status in (("pass",0,"PASS"),("review",3,"REVIEW"),("fail",1,"FAIL")):
            raw=(ROOT/f"examples/{name}.json").read_bytes()
            first=self.run_raw(raw)
            self.assertEqual(first,self.run_raw(raw))
            self.assertEqual((first[0],first[1]["status"]),(code,status))
            d=json.loads(raw)
            self.assertEqual(first[1],expected_report(d["set_a"],d["set_b"],d["claims"]))

    def test_exhaustive_pair_oracle(self):
        universe=["a","A","é","e\u0301","a ","𐍈"]
        combos=[[u for i,u in enumerate(universe) if bits>>i&1] for bits in range(1<<len(universe))]
        for a,b in itertools.product(combos,repeat=2):
            claims=independent_counts(a,b)
            self.assertEqual(audit.audit(document(a,b)),expected_report(a,b,claims))
            # Every field independently tested absent, mismatched and mismatch + absence.
            for field in FIELDS:
                omitted=dict(claims)
                omitted.pop(field)
                self.assertEqual(audit.audit(document(a,b,omitted)),expected_report(a,b,omitted))
                wrong=dict(claims)
                wrong[field]+=1
                self.assertEqual(audit.audit(document(a,b,wrong)),expected_report(a,b,wrong))
                wrong.pop(next(x for x in FIELDS if x!=field))
                self.assertEqual(audit.audit(document(a,b,wrong)),expected_report(a,b,wrong))

    def test_random_permutations_and_cli(self):
        rng=random.Random(926104)
        universe=["id-"+str(i) for i in range(120)]+["x ","x"," x","ß","ss","Ω","ω","物"," "]
        for i in range(128):
            a=rng.sample(universe,rng.randrange(len(universe)+1))
            b=rng.sample(universe,rng.randrange(len(universe)+1))
            claims=independent_counts(a,b)
            expected=expected_report(a,b,claims)
            actual=audit.audit(document(a,b))
            self.assertEqual(actual,expected)
            rng.shuffle(a);rng.shuffle(b)
            self.assertEqual(audit.audit(document(a,b)),expected)
            if i<32:
                if i%4==1: claims.pop(FIELDS[i%5])
                if i%4==2: claims[FIELDS[i%5]]+=3
                if i%4==3:
                    claims.pop(FIELDS[i%5])
                    claims[FIELDS[(i+1)%5]]+=3
                raw=json.dumps(document(a,b,claims),ensure_ascii=False).encode()
                code,result,_=self.run_raw(raw)
                exp=expected_report(a,b,claims)
                self.assertEqual(result,exp)
                self.assertEqual(code,{"PASS":0,"FAIL":1,"REVIEW":3}[exp["status"]])

    def test_literal_identities_and_limits(self):
        a=["a","A","a "," a"," ","é","e\u0301","𐍈","x"*256,"a\u200d"]
        b=["a","A"," ","é","𐍈"]
        raw=json.dumps(document(a,b),ensure_ascii=False).encode()
        code,result,output=self.run_raw(raw)
        self.assertEqual(code,0)
        self.assertEqual(result,expected_report(a,b,independent_counts(a,b)))
        self.assertNotIn(("x"*256).encode(),output)
        # Maximum each declared set with compact disjoint IDs. Input byte cap
        # and array count cap are independent.
        a=[f"a{i:03x}" for i in range(4096)]
        b=[f"b{i:03x}" for i in range(4096)]
        raw=json.dumps(document(a,b,{"union_count":8192,"intersection_count":0,"a_only_count":4096,
                          "b_only_count":4096,"symmetric_difference_count":8192}),separators=(",",":")).encode()
        self.assertLessEqual(len(raw),65536)
        code,report,_=self.run_raw(raw)
        self.assertEqual(code,0)
        self.assertEqual(report["checks"]["union_count"]["expected"],8192)
        empty=json.dumps(document([],[])).encode()
        self.assertEqual(self.run_raw(empty+b" "*(65536-len(empty)))[0],0)
        self.assertEqual(self.run_raw(empty+b" "*(65537-len(empty)))[0],2)

    def test_invalid_inputs(self):
        malformed=[b'',b'\xff',b'\xef\xbb\xbf{}',b'{"schema_version":1,"schema_version":1}',
                   b'{"x":NaN}',b'{"x":Infinity}',b'['*3000+b']'*3000,
                   b'{"schema_version":1,"set_a":[],"set_b":[],"claims":{"union_count":0,"union_count":0}}',
                   b'{"schema_version":1,"set_a":[],"set_b":[],"claims":{"union_count":0e0}}',
                   b'{"schema_version":1,"set_a":[],"set_b":[],"claims":{"union_count":1.0}}',
                   b'{"schema_version":1,"set_a":[],"set_b":[],"claims":{"union_count":9999999999999999999999999}}',
                   b'{"schema_version":1,"set_a":["secret-token","secret-token"],"set_b":[],"claims":{}}']
        base=document(["a"],["b"])
        changes=[("schema_version",True),("schema_version",2),("schema_version","1"),
                 ("set_a",None),("set_b",{}),("set_a",["a","a"]),("set_b",["bad","bad"]),
                 ("set_a",[""]),("set_a",[1]),("set_a",[True]),("set_a",["x"*257]),
                 ("set_a",["a\x00"]),("set_a",["a\x7f"]),("set_a",["\u0085"]),
                 ("set_a",["\ud800"]),("set_a",["\udfff"]),("set_a",[str(i) for i in range(4097)]),
                 ("claims",None),("claims",[]),("claims",{"set_c_count":5}),
                 ("claims",{"union_count":True}),("claims",{"union_count":"2"}),
                 ("claims",{"union_count":-1}),("claims",{"union_count":1<<63}),
                 ("claims",{"intersection_count":None}),("extra",{})]
        for k,v in changes:
            d=copy.deepcopy(base);d[k]=v;malformed.append(json.dumps(d).encode())
        for k in ("set_a","set_b","claims","schema_version"):
            d=copy.deepcopy(base);d.pop(k);malformed.append(json.dumps(d).encode())
        for raw in malformed:
            code,result,out=self.run_raw(raw)
            self.assertEqual(code,2,raw[:200])
            self.assertEqual(set(result),{"status","error"})
            self.assertEqual(result["status"],"INVALID")
            self.assertNotIn(b"secret-token",out)

    def test_valid_large_count_is_fail_not_invalid(self):
        d=document([],[],{"union_count":(1<<63)-1})
        code,result,_=self.run_raw(json.dumps(d).encode())
        self.assertEqual(code,1)
        self.assertEqual(result["checks"]["union_count"],{"status":"FAIL","expected":0,"claim":(1<<63)-1})

    @unittest.skipUnless(os.name=="posix","POSIX special-file controls")
    def test_special_files(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            (p/"real").write_text(json.dumps(document([],[])))
            (p/"link").symlink_to(p/"real")
            os.mkfifo(p/"fifo")
            for path in (p,p/"link",p/"fifo",p/"missing"):
                proc=subprocess.run([sys.executable,str(SCRIPT),str(path)],capture_output=True,timeout=2)
                self.assertEqual(proc.returncode,2)
                self.assertEqual(json.loads(proc.stdout)["status"],"INVALID")


if __name__=="__main__":
    unittest.main()
