# Adds the DSP load count to a copy of dsp56300.c: mk_dsp.py <in> <out>. One line per 441 output frames goes to $DSP_PROF.
import sys
s=open(sys.argv[1]).read()
def r(a,b,n=1):
    global s
    assert s.count(a)>=1,a; s=s.replace(a,b,n)
r("#define DSP_JIT_X64 1","/* measuring build: interpreter only */")
r("static bool dsp_exec_c(Dsp56300 *d, unsigned budget,","""static uint64_t pf_insn, pf_flow, pf_busy, pf_busy_flow, pf_idle, pf_li, pf_lf, pf_fmax, pf_fb, pf_slots;
static bool pf_on;
static FILE *pf_file;
static bool dsp_exec_c(Dsp56300 *d, unsigned budget,""")
r("""        --budget;                                                       \\
""","""        --budget;                                                       \\
        pf_insn++; pf_flow += next_pc != pc + ins->words;               \\
""")
r("""        if (dsp_idle_pass(d) && idle_budget && dsp_at_pass_count(d, pc)) {""","""        bool pf_same = dsp_idle_pass(d);
        if (pf_same) pf_idle += pf_insn - pf_li;
        else { pf_busy += pf_insn - pf_li; pf_busy_flow += pf_flow - pf_lf; }
        pf_li = pf_insn; pf_lf = pf_flow;
        if (pf_same && !pf_on && idle_budget && dsp_at_pass_count(d, pc)) {""")
r("    dsp_run_cycles(d, budget);\n\n    /* ESAI RX0","""    dsp_run_cycles(d, budget);
    if (!pf_file) { const char *e = getenv("DSP_PROF"); pf_on = e != NULL; pf_file = fopen(e ? e : "/dev/null", "w"); }
    /* virtual ms, busy instructions, jumps among them, idle instructions, busiest single frame */
    if (!(++pf_slots & 1)) { uint64_t b = pf_busy - pf_fb; pf_fb = pf_busy; if (b > pf_fmax) pf_fmax = b; }
    if (pf_slots % 882 == 0) { fprintf(pf_file, "%lld %llu %llu %llu %llu\\n", (long long)(qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL) / 1000000), (unsigned long long)pf_busy, (unsigned long long)pf_busy_flow, (unsigned long long)pf_idle, (unsigned long long)pf_fmax); fflush(pf_file); pf_busy = pf_busy_flow = pf_idle = pf_fmax = pf_fb = 0; }

    /* ESAI RX0""")
open(sys.argv[2],'w').write(s)
