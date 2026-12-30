# Makes the load-measuring plugin from the emulator's cache model: one CSV line per firmware millisecond.
import sys
s=open(sys.argv[1]).read()
def r(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a); s=s.replace(a,b)
r("    int8_t pref_reg;" if "    int8_t pref_reg;" in s else "pref_reg;","    int8_t pref_reg; int cost, region; bool slot;" if "    int8_t pref_reg;" in s else "pref_reg; int cost, region; bool slot;")
r("static void insn_exec(unsigned int vcpu, void *udata)\n{","""static void insn_exec(unsigned int vcpu, void *udata)
{""")
r("static struct qemu_plugin_register *reg_r[16];\n","""static struct qemu_plugin_register *reg_r[16];
/* Regions: 0 idle, 1 stretch task, 2 feeder interrupt, 3 the rest. Per region: cycles without memory, line
 * fills in quarters (a write-back is three), accesses around the cache. */
#define TICK_COUNTER 0x0CD2DCC0u
typedef struct { uint64_t c, f, u; } Load;
static Load ld[4]; static FILE *ld_file; static uint32_t ld_pc, ld_idle0, ld_idle1, ld_s0, ld_s1; static unsigned ld_size; static bool ld_slot;
static int ld_depth, ld_feed_depth = -1; static Load ld_f0, ld_fmax; static int ld_now = 3; static uint64_t ld_feeds;
static uint64_t cost_of(const Load *a, const Load *b) { return a->c - b->c + (a->f - b->f) * 12 + (a->u - b->u) * 24; }
static void all(Load *t) { memset(t, 0, sizeof *t); for (int i = 1; i < 4; i++) { t->c += ld[i].c; t->f += ld[i].f; t->u += ld[i].u; } }
static void ms_line(void)
{
    if (!ld_file) { const char *e = getenv("LOAD_CSV"); ld_file = fopen(e ? e : "/dev/null", "w"); setvbuf(ld_file, NULL, _IOLBF, 4096); }
    for (int i = 0; i < 4; i++) fprintf(ld_file, "%" PRIu64 " %" PRIu64 " %" PRIu64 " ", ld[i].c, ld[i].f, ld[i].u);
    fprintf(ld_file, "%" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 "\\n", ld_feeds, ld_fmax.c, ld_fmax.f, ld_fmax.u);
    memset(&ld_fmax, 0, sizeof ld_fmax);
}
""")
r("    g.fetch++;\n    in->stat->fetch++;\n","""    g.fetch++;
    in->stat->fetch++;
    {
        int reg = in->region == 1 ? 0 : ld_feed_depth >= 0 ? 2 : in->region == 2 ? 1 : 3;
        ld_now = reg;
        ld[reg].c += in->cost + (pc != ld_pc + ld_size ? (ld_slot ? 1 : 2) : 0);
        ld_slot = in->slot; ld_pc = pc; ld_size = in->size;
        if (pc == 0x0C06E118u && ld_feed_depth < 0) { ld_feed_depth = ld_depth; all(&ld_f0); ld_feeds++; }
    }
""")
r("    if (in->rte) {\n        g.rte++;\n","""    if (in->rte) {
        g.rte++;
        if (ld_feed_depth >= 0 && ld_depth <= ld_feed_depth) {
            Load t, d; all(&t);
            d.c = t.c - ld_f0.c; d.f = t.f - ld_f0.f; d.u = t.u - ld_f0.u;
            Load z = {0}; if (cost_of(&d, &z) > cost_of(&ld_fmax, &z)) ld_fmax = d;
            ld_feed_depth = -1;
        }
        if (ld_depth > 0) ld_depth--;
""")
r("    g.entries++;\n","    g.entries++; ld_depth++; ld[3].c += 8;\n")
r("    in->rte = size == 2 &&","""    {
        unsigned op = bytes[0] << 8 | bytes[1], hi = op >> 12, lo = op & 15; int c = 1;
        if ((hi == 0 || hi == 4) && lo == 15) c = 3;                       /* mac.l, mac.w */
        else if ((hi == 0 && lo == 7) || (hi == 2 && lo >= 14) || (hi == 3 && (lo == 5 || lo == 13))) c = 2;   /* multiplies */
        else if (hi == 4 && ((op & 0xFF) == 0x94 || (op & 0xFF) == 0x84)) c = 36;   /* divs, divu */
        else if (hi == 15 && lo == 3) c = 10;                              /* fdiv */
        in->cost = c;
        in->slot = (hi == 10 || hi == 11) || (hi == 8 && ((op >> 8 & 15) == 13 || (op >> 8 & 15) == 15)) || op == 0x000B || op == 0x002B || (hi == 4 && ((op & 0xFF) == 0x0B || (op & 0xFF) == 0x2B)) || (hi == 0 && ((op & 0xFF) == 0x03 || (op & 0xFF) == 0x23));
        in->region = (pc >= ld_idle0 && pc < ld_idle1) || pc == 0x0C03197Eu ? 1 : (pc & 0x1FFFFFFF) >= ld_s0 && (pc & 0x1FFFFFFF) < ld_s1 ? 2 : 0;
    }
    in->rte = size == 2 &&""")
r("    value_bytes(info, val, size);\n","    value_bytes(info, val, size);\n    if (a == TICK_COUNTER && store) ms_line();\n")
s=s.replace("    g.writeback++;\n","    g.writeback++; ld[ld_now].f += 3;\n").replace("        g.rd_miss++;\n","        g.rd_miss++; ld[ld_now].f += 4;\n").replace("        g.wr_miss++;\n        st->wr_miss++;\n        w = victim","        g.wr_miss++; ld[ld_now].f += 4;\n        st->wr_miss++;\n        w = victim").replace("    g.ic_miss++;\n","    g.ic_miss++; ld[ld_now].f += 4;\n").replace("        g.unc_wr++;\n","        g.unc_wr++; ld[ld_now].u++;\n").replace("    g.unc_rd++;\n","    g.unc_rd++; ld[ld_now].u++;\n")
r('    opt_out = g_strdup("cdj850-cache");\n','''    opt_out = g_strdup("cdj850-cache");
    { const char *e = getenv("LOAD_RANGES"); if (e) sscanf(e, "%x,%x,%x,%x", &ld_idle0, &ld_idle1, &ld_s0, &ld_s1); }
''')
open(sys.argv[2],'w').write(s)
