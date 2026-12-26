"""Makes the functions in contract_lean.go that go2lean can read in place of those that Go runs: from (*simdDecoder).ops, opsCopy and six functions with parts of it,
and from the functions in encode.go that fill the hash tables of a dictionary, those in TABLES.

check.py fails if contract_lean.go has something else, but for the //lean: lines. What a person has to check is that the changes below mean the same; the comments on opsCopy and insertBytes say why they do."""
import re
# Four parts become functions, so that each has a proof of its own: where a part begins, what comes after it, the call in its place, how the function begins, the changes in it, and what it returns.
CUTS=[
("\t\tcounts := s.ent == nil","\t\t// Only blocks with a dictionary may",
 "\t\tcounts, out, nLit, nOff, nEsc, nEnt, entBits, ok := tokensCopy(&c, ent)\n",
 "func tokensCopy(c *simdChunk, ent *dictPhrases) (counts bool, out, nLit, nOff, nEsc, nEnt, entBits int, ok bool) {",
 [("counts := ","counts = "),("\t\tvar out, nLit, nOff, nEsc, nEnt, entBits int\n",""),("s.ent","ent"),("&c","c")],"counts, out, nLit, nOff, nEsc, nEnt, entBits, ok"),
("\t\tvar sumLL, nLLEsc int\n","\t\tif !ok {","\t\tsumLL, nLLEsc, ok := lengthsCopy(&c, counts, nLit)\n",
 "func lengthsCopy(c *simdChunk, counts bool, nLit int) (sumLL, nLLEsc int, ok bool) {",[("\t\tvar sumLL, nLLEsc int\n",""),("&c","c")],"sumLL, nLLEsc, ok"),
("\t\tif counts {\n\t\t\tsimdCountOffc(&c)","\t\tif !ok {","\t\tok = symbolsCopy(&c, counts, nOff)\n",
 "func symbolsCopy(c *simdChunk, counts bool, nOff int) (ok bool) {",[("&c","c")],"ok"),
("\t\tvar sumEsc int\n","\t\tout += sumLL + sumEsc","\t\tsumEsc := escapesCopy(&c, counts, nEsc)\n",
 "func escapesCopy(c *simdChunk, counts bool, nEsc int) (sumEsc int) {",[("\t\tvar sumEsc int\n",""),("&c","c")],"sumEsc"),
]
# The changes in the rest.
SUBS=[
("func (s *simdDecoder) ops(dst, body []byte, end, limit, size int, st *[4]int, lr *simdReader, h *xxh3.Hasher) bool {",
 "func opsCopy(dst, body, cont []byte, ent *dictPhrases, dict bool, end, limit, size int, st *[4]int) bool {\n\tnLits := 0"),
("tok, nTok, _, ok := s.stream(&r, simdTok, 1, limit, s.tok[:])","r1, tok, nTok, _, ok := streamCopy(r, simdTok, 1, limit)\n\t\tr = r1\n\t\troom := len(tok)"),
("c.ll, c.nLL, _, ok = s.stream(&r, simdLL, nLit, nLit, s.ll[:])","r, c.ll, c.nLL, _, ok = streamCopy(r, simdLL, nLit, nLit)"),
("c.offc, c.nOff, _, ok = s.stream(&r, simdOffc, nOff, nOff, s.offc[:])","r, c.offc, c.nOff, _, ok = streamCopy(r, simdOffc, nOff, nOff)"),
("c.esc, c.nEsc, _, ok = s.stream(&r, simdEsc, nEsc, nEsc, s.esc[:])","r, c.esc, c.nEsc, _, ok = streamCopy(r, simdEsc, nEsc, nEsc)"),
("r := simdReader{recs: body[end-n-int(t) : end-n], body: body, end: end - n - int(t)}","r := readerCopy{recs: int(t), end: end - n - int(t), size: len(body)}"),
("len(r.recs) > 0; i++","r.recs > 0; i++"),
("flags := r.recs[0]\n\t\tr.recs = r.recs[1:]","flags := recCopy(i)\n\t\tr.recs--"),
("binary.Uvarint(r.recs)","uvarintCopy(r.recs)"),
("r.recs = r.recs[m:]","r.recs -= m"),
("c.raw = body[r.pos:]","c.raw = rawCopy(r.pos, len(body))"),
("rvarint(body[:end])","rvarintCopy(end)"),
("s.ent","ent"),
("s.cont","cont"),
("s.dict == nil","!dict"),
("if st[1]+need > len(s.lits) && !s.fill(lr, st[1], need, size) {\n\t\t\treturn false\n\t\t}",
 "if st[1]+need > nLits {\n\t\t\tif nLits, ok = fillCopy(nLits, size); !ok {\n\t\t\t\treturn false\n\t\t\t}\n\t\t}"),
("s.chunkLits(st[1], st[1]+need)","chunkLitsCopy(st[1], st[1]+need, size)\n\t\tloadable(room, nTok)"),
("len(s.lits)","nLits"),
("\t\tif h != nil {\n\t\t\t// The output before st[0] is final: the executors only write past it.\n\t\t\th.Write(dst[d-o : st[0]-o])\n\t\t}\n",
 "\t\thashed(dst[d-o : st[0]-o])\n"),
]
# Two parts of what is left then become functions too: one reads a chunk, and the other runs it.
OUTER=[
("\t\tflags := recCopy(i)","\t\t// Each literal escape adds",
 "\t\tvar c simdChunk\n\t\tr1, room, nTok, nEnt, out, sumLL, sumEsc, nLLEsc, exact, ok := chunkCopy(&c, r, i, ent, dict, limit, st[0], o+len(dst))\n\t\tr = r1\n\t\tif !ok {\n\t\t\treturn false\n\t\t}\n",
 "func chunkCopy(c *simdChunk, r readerCopy, i int, ent *dictPhrases, dict bool, limit, d, end int) (q readerCopy, has, n, ents, total, sum, extra, long int, first, good bool) {",
 [("return false","return r, 0, 0, 0, 0, 0, 0, 0, false, false"),("c := simdChunk{","*c = simdChunk{"),("&c","c"),("st[0]","d"),("o+len(dst)","end"),("len(body)","r.size")],"r, room, nTok, nEnt, out, sumLL, sumEsc, nLLEsc, exact, true"),
("\t\td := st[0]\n","\t}\n\treturn r.pos == r.end","\t\tif !runCopy(&c, dst, cont, lits, ent, exact, o, at, nLits, out, nEnt, st) {\n\t\t\treturn false\n\t\t}\n",
 "func runCopy(c *simdChunk, dst, cont, lits []byte, ent *dictPhrases, exact bool, o, at, nLits, out, nEnt int, st *[4]int) bool {",[("&c","c")],"true"),
]
def change(t,l):
    for a,b in l:
        if a not in t: raise ValueError('the function does not have: '+a)
        t=t.replace(a,b)
    return t
def copies(ops):
    """The text of the functions, from that of ops, by their names."""
    parts=[]
    def cut(t,cuts):
        for begin,after,call,head,changes,ret in cuts:
            i=t.index(begin); j=t.index(after,i); part=change(t[i:j],changes); t=t[:i]+call+t[j:]
            parts.append(head+'\n'+re.sub(r'(?m)^\t','',part)+'\treturn '+ret+'\n}\n')
        return t
    ops=cut(change(cut(ops,CUTS),SUBS),OUTER)
    if left:=[l for t in [ops]+parts for l in re.findall(r'.*\bs\..*',t)]: raise ValueError('a copy would use the decoder: '+left[0])
    # The streams of a chunk can be parts of body, which the copies don't know: they may only ask for its length.
    if left:=re.findall(r'.*\bbody\b.*','\n'.join(re.sub(r'len\(body\)','',t) for t in [ops.replace('dst, body, cont []byte','',1)]+parts)): raise ValueError('a copy would use body: '+left[0])
    return {re.match(r'func (\w+)',t)[1]:t for t in [ops]+parts}

# The functions in encode.go, and what is made from each: its name, and the changes.
CASES='\t\tcase dictU16:\n\t\t\tdictInsert(w.u16[i], buf, from, to, h)\n\t\tcase dictU32:\n\t\t\tdictInsert(w.u32[i], buf, from, to, h)\n\t\tcase dictU64:\n\t\t\tfor p, t64 := from, w.u64[i]; p < to; p++ {\n\t\t\t\tx := h.at(buf, p)\n\t\t\t\tt64[x] = uint64(p) | t64[x]<<32\n\t\t\t}\n'
RANGE=('\tfor i, t := range c.tabs {\n','\tfor i := range c.tabs {\n\t\tt := c.tabs[i]\n')
def put(n): return (f'binary.LittleEndian.PutUint{8*n}(tab[{n}*h.at(buf, p):], uint{8*n}(p))',f'x := off + {n}*h.at(buf, p)\n\t\t\t\tbinary.LittleEndian.PutUint{8*n}(tab[x:], uint{8*n}(p))')
TABLES=dict(
insert=('insertBytes',[('insert(w *dictWork, buf []byte,','insertBytes(tab, buf []byte,'),('\ttab := w.b\n','\toff := 0\n'),RANGE,('\t\tswitch c.kind {\n'+CASES+'\t\tcase dictB16:\n','\t\tif c.kind == dictB16 {\n'),('\t\tcase dictB32:\n','\t\t} else {\n'),
  put(2),put(4),('tab = tab[2<<t.bits:]','off += 2 << t.bits'),('tab = tab[4<<t.bits:]','off += 4 << t.bits')]),
alloc=('size',[('alloc() *dictWork','size() int'),('\t\t\tbreak\n','\t\t\treturn size\n'),('\tw := new(dictWork)\n',''),RANGE,('\t\tcase dictU16:\n\t\t\tw.u16[i] = make([]uint16, 1<<t.bits)\n\t\tcase dictU32:\n\t\t\tw.u32[i] = make([]uint32, 1<<t.bits)\n\t\tcase dictU64:\n\t\t\tw.u64[i] = make([]uint64, 1<<t.bits)\n',''),
  ('\tif size > 0 {\n\t\tw.b = make([]byte, size)\n\t}\n\treturn w\n','\treturn size\n')]),
dictMaster=('masterBytes',[('func (d *Dict) dictMaster(c int) *dictWork {\n\tt := &d.encoder().tabs[c]\n\tt.once.Do(func() {\n','func (c *dictClass) masterBytes(content []byte) []byte {\n'),('\t\tt.master = dictClasses[c].alloc()\n','\ttab := make([]byte, c.size())\n'),
  ('\t\tdictClasses[c].insert(t.master,','\tc.insertBytes(tab,'),('d.content','content'),('\t})\n\treturn t.master\n','\treturn tab\n')]),
dictPrepare=('prepareBytes',[('func (d *Dict) dictPrepare(c, setup int, w *dictWork, zero bool, buf []byte, s0 int) {\n\tcl := &dictClasses[c]\n','func (c *dictClass) prepareBytes(setup int, tab []byte, zero bool, master, buf []byte, s0 int) {\n'),
  ('w.clear()','clear(tab)'),('cl.insert(w,','c.insertBytes(tab,'),('w.load(d.dictMaster(c))','copy(tab, master)')]),
dictBContent=('dictBTable',[('func (d *Dict) dictBContent(hash uint8) []uint32 {\n\tt := &d.encoder().bTabs[hash/dictBLong]\n\tt.once.Do(func() {\n\t\tbits := dictBBits(len(d.content))\n','func dictBTable(content []byte, n int, hash, bits uint8) []uint32 {\n'),
  ('\t\tc := d.content[:len(d.content)+8]\n',''),('h.at(c, p)','h.at(content, p)'),('len(d.content)','n'),('\t\tt.t = tab\n\t})\n\treturn t.t\n','\t\treturn tab\n'),('\n\t\t','\n\t')]),
)
def tables(func):
    """The text of the functions for hash tables, by their names. func(name) is the text of a function in encode.go."""
    return {name:change(func(f),l) for f,(name,l) in TABLES.items()}
