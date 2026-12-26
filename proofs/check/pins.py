#!/usr/bin/env python3
"""Go code that can only be checked by reading it: no proof is about it, and no other comparison shows a change in it. check.py fails if its text is not what check/pins.txt has a hash of.

The functions in contract_lean.go that go2lean reads are made from those that Go runs, with some calls replaced. The copies can't show memory that two values share: if
dictWork.load made a table a part of the dictionary's own instead of copying it, or if (*simdDecoder).stream wrote into the array of another stream, the copies and the proofs
would stay the same. So these are pinned:

  - every function marked //lean:trusted, with its contract, and the function that Go runs in its place
  - every function that uses a simdDecoder, but for ops, which gocopy.py copies
  - every function that uses the tables that a dictionary keeps, what fills or restores a table, and what decides which of these runs
  - the types that say which memory is whose

A new function of these kinds has no pin, so it fails too. What they call in other packages is not pinned.

After a change, read each function that check.py names. Its contract has to be right, and each stream and each table has to be memory of its own that nothing else writes.
Then write the new pins:

    python3 check/pins.py > check/pins.txt"""
import hashlib,os,re,sys
STAND='decode-simd-run_lean.go'
USES=[r'\bsimdDecoder\b',r'\bdictMaster\(|\.master\b']
NAMED='dictWork.load dictWork.clear dictClass.restore dictRestore dictSetupFor dictBMaxFor dictSectionBlock parseDictPhrases'.split()
TYPES='simdDecoder simdReader dictWork dictTabs dictEnc'.split()
def bare(t):
    """Without comments and layout."""
    return ' '.join(re.sub(r'"(?:\\.|[^"\\\n])*"|`[^`]*`|\'(?:\\.|[^\'\\\n])+\'|//[^\n]*|/\*.*?\*/',lambda m:' ' if m[0][0]=='/' else m[0],t,flags=re.S).split())
def functions(text):
    """Each function with a body: its name, with the type of its receiver, the lines with //lean: before it, and its text."""
    for m in re.finditer(r'^((?://[^\n]*\n)*)func (?:\((?:\w+ )?\*?(\w+)[^()]*\) )?(\w+)([^\n]*)\n',text,re.M):
        if m[4][-1] in '{(,': body=text[m.end(1):text.index('\n}\n',m.start(4))+3]
        elif m[4][-1]=='}': body=text[m.end(1):m.end()]
        else: continue
        yield (m[2]+'.' if m[2] else '')+m[3],''.join(re.findall(r'^//lean:[^\n]*\n',m[1],re.M)),body
def pins(root,copied=('simdDecoder.ops',)):
    """What to pin, by its file and its name: the hash of its text."""
    texts={f:open(os.path.join(root,f)).read() for f in sorted(os.listdir(root)) if f.endswith('.go') and not f.endswith('_test.go')}
    stand={n:c for n,c,_ in functions(texts[STAND]) if '//lean:trusted\n' in c}; found={}; seen=set()
    def add(f,name,text): found[f+' '+name]=hashlib.sha256(text.encode()).hexdigest()[:32]
    for f,t in texts.items():
        for name,contract,body in functions(t):
            real=f!=STAND and name in stand and '!lean' in t.split('package',1)[0]
            if real: contract=stand[name]
            if '//lean:trusted\n' in contract or not f.endswith('_lean.go') and name not in copied and (name in NAMED or any(re.search(r,bare(body)) for r in USES)):
                add(f,name,contract+bare(body)); seen.add(name)
        for name in TYPES:
            for m in re.finditer(rf'^type {name} struct \{{\n.*?^\}}\n',t,re.M|re.S): add(f,'type '+name,bare(m[0])); seen.add(name)
    if lost:={*NAMED,*TYPES,*stand}-seen: raise ValueError('not in the Go code any more: '+', '.join(sorted(lost)))
    return found
def write(found): return ''.join(f'{h} {n}\n' for n,h in sorted(found.items()))
def changed(found,text):
    """The names of what has another text than when the pins were written, or has none, or is gone."""
    old=dict(l.split(' ',1)[::-1] for l in text.splitlines()); return sorted(n for n in {*old,*found} if old.get(n)!=found.get(n))
if __name__=='__main__': sys.stdout.write(write(pins(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))))
