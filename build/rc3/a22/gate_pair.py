"""gate_pair.py RC3_GATES_DIR RC21_GATES_DIR OUT -- (agent 22) the two gate tables side by side, gate by gate, plus
checks.py's rules (each rule's verdict and summary from checks.txt)."""
import re, sys, collections
def table(d):
    t = collections.OrderedDict()
    for l in open(d + '/gate_table.txt'):
        m = re.match(r'gate (\S+)\s+exit (\S+)\s+(\S+)\s+(.*)', l.rstrip())
        if m: t[m.group(1)] = (m.group(3), m.group(4).strip())
    return t
def rules(d):
    t = collections.OrderedDict()
    for l in open(d + '/checks.txt'):
        m = re.match(r'(FAIL|PASS|info)\s+(\w+): (.*)', l.rstrip())
        if m: t[m.group(2)] = (m.group(1), m.group(3))
    return t
a, b = table(sys.argv[1]), table(sys.argv[2])
ra, rb = rules(sys.argv[1]), rules(sys.argv[2])
out = ["# RC3 (%s) against RC2.1 (%s), by the same gates.sh" % (sys.argv[1], sys.argv[2]), ""]
for k in list(a) + [k for k in b if k not in a]:
    va, vb = a.get(k, ('-', '')), b.get(k, ('-', ''))
    out += ["%-16s RC3   %-5s %s" % (k, va[0], va[1][:230]), "%-16s RC2.1 %-5s %s" % ('', vb[0], vb[1][:230])]
out += ["", "# checks.py rules"]
for k in list(ra) + [k for k in rb if k not in ra]:
    va, vb = ra.get(k, ('-', '')), rb.get(k, ('-', ''))
    out += ["%-16s RC3   %-5s %s" % (k, va[0], va[1][:230]), "%-16s RC2.1 %-5s %s" % ('', vb[0], vb[1][:230])]
open(sys.argv[3], 'w').write('\n'.join(out) + '\n')
print(len(a), len(b), len(ra), len(rb))
