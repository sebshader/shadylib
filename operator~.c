#include "shadylib.h"
#include <math.h>

static t_class *operator_class;

typedef struct _operator {
    t_object x_obj;
    t_float x_f;
    union shadylib_floatpoint invals[2];
    int num; /* number of msg inlets: 0, 1, or 2
        0 is all signals, 1 is an add inlet,
        2 is a multiply inlet and an add inlet */
    uint64_t x_phase; /* in cycles, with OPERATOR_FRACBITS fraction bits */
    double x_conv;  /* from Hz to that */
} t_operator;

/* The phase is fixed point: it wraps by itself, and adding integers is quick
enough that the next sample rarely waits. Each phase depends on the one before,
so a chunk of them is worked out first, and their sines can then be taken
several at a time */
#define OPERATOR_CHUNK 64
#define OPERATOR_FRACBITS 48
#define OPERATOR_CYCLE ((double)((uint64_t)1 << OPERATOR_FRACBITS))

/* write the top 32 bits of the phase of each sample, and return the phase that
comes after */
static inline uint64_t operator_phases(uint64_t phase, double conv,
    const t_sample *in, uint32_t *phases, int n)
{
    int i;
    for (i = 0; i < n; i++) {
        phases[i] = (uint32_t)(phase >> (OPERATOR_FRACBITS - 32));
        phase += (uint64_t)(int64_t)(in[i]*conv);
    }
    return phase;
}

static inline t_sample operator_sine(uint32_t phase) {
    /* read as signed, it's from -.5 to .5 cycles */
    return shadylib_sin2pi_reduced((t_sample)(int32_t)phase
        * (t_sample)(1.0/4294967296.0));
}

static t_int *op_perf0(t_int *w) {
    t_operator *x = (t_operator *)(w[1]);
    t_sample *in = (t_sample *)(w[2]);
    t_sample *out = (t_sample *)(w[3]);
    int n = (int)(w[4]);
    t_sample *mul = x->invals[0].vec;
    t_sample *add = x->invals[1].vec;
    uint32_t phases[OPERATOR_CHUNK];
    uint64_t phase = x->x_phase;
    int done, i;
    for (done = 0; done < n; done += OPERATOR_CHUNK) {
        int k = shadylib_min(n - done, OPERATOR_CHUNK);
        phase = operator_phases(phase, x->x_conv, in + done, phases, k);
        SHADYLIB_VECTORIZE
        for (i = 0; i < k; i++)
            out[done + i] = operator_sine(phases[i])*mul[done + i] + add[done + i];
    }
    x->x_phase = phase;
    return (w+5);
}

static t_int *op_perf1(t_int *w) {
    t_operator *x = (t_operator *)(w[1]);
    t_sample *in = (t_sample *)(w[2]);
    t_sample *out = (t_sample *)(w[3]);
    int n = (int)(w[4]);
    t_sample *mul = x->invals[0].vec;
    t_float add = x->invals[1].val;
    uint32_t phases[OPERATOR_CHUNK];
    uint64_t phase = x->x_phase;
    int done, i;
    for (done = 0; done < n; done += OPERATOR_CHUNK) {
        int k = shadylib_min(n - done, OPERATOR_CHUNK);
        phase = operator_phases(phase, x->x_conv, in + done, phases, k);
        SHADYLIB_VECTORIZE
        for (i = 0; i < k; i++)
            out[done + i] = operator_sine(phases[i])*mul[done + i] + add;
    }
    x->x_phase = phase;
    return (w+5);
}

static t_int *op_perf2(t_int *w) {
    t_operator *x = (t_operator *)(w[1]);
    t_sample *in = (t_sample *)(w[2]);
    t_sample *out = (t_sample *)(w[3]);
    int n = (int)(w[4]);
    t_float mul = x->invals[0].val;
    t_float add = x->invals[1].val;
    uint32_t phases[OPERATOR_CHUNK];
    uint64_t phase = x->x_phase;
    int done, i;
    for (done = 0; done < n; done += OPERATOR_CHUNK) {
        int k = shadylib_min(n - done, OPERATOR_CHUNK);
        phase = operator_phases(phase, x->x_conv, in + done, phases, k);
        SHADYLIB_VECTORIZE
        for (i = 0; i < k; i++)
            out[done + i] = operator_sine(phases[i])*mul + add;
    }
    x->x_phase = phase;
    return (w+5);
}

static void operator_dsp(t_operator *x, t_signal **sp) {
    x->x_conv = OPERATOR_CYCLE/sp[0]->s_sr;
    switch(x->num) {
        case 0:
            x->invals[0].vec = sp[1]->s_vec;
            x->invals[1].vec = sp[2]->s_vec;
            dsp_add(op_perf0, 4, x, sp[0]->s_vec, sp[3]->s_vec, sp[0]->s_n);
            break;
        case 1:
            x->invals[0].vec = sp[1]->s_vec;
            dsp_add(op_perf1, 4, x, sp[0]->s_vec, sp[2]->s_vec, sp[0]->s_n);
            break;
        case 2:
            dsp_add(op_perf2, 4, x, sp[0]->s_vec, sp[1]->s_vec, sp[0]->s_n);
            break;
        default:;
    }
}

static void operator_ft1(t_operator *x, t_float f)
{
    double phase = f + 0.25;
    x->x_phase = (uint64_t)((phase - floor(phase))*OPERATOR_CYCLE);
}

static void *operator_new(t_symbol* SHADYLIB_UNUSED(s), int argc, t_atom *argv) {
    t_operator *x = (t_operator *)pd_new(operator_class);
    x->x_phase = (uint64_t)(0.25*OPERATOR_CYCLE); /* cosine */
    outlet_new(&x->x_obj, &s_signal);
    switch(argc) {
        default:;
        case 3:
            x->x_f = atom_getfloatarg(2, argc, argv);
        case 2:
            floatinlet_new(&x->x_obj, &x->invals[0].val);
            x->invals[0].val = atom_getfloatarg(0, argc, argv);
            floatinlet_new(&x->x_obj, &x->invals[1].val);
            x->invals[1].val = atom_getfloatarg(1, argc, argv);
            x->num = 2;
            break;
        case 1:
            inlet_new(&x->x_obj, &x->x_obj.ob_pd, &s_signal, &s_signal);
            floatinlet_new(&x->x_obj, &x->invals[1].val);
            x->invals[1].val = atom_getfloatarg(0, argc, argv);
            x->num = 1;
            break;
        case 0:
            inlet_new(&x->x_obj, &x->x_obj.ob_pd, &s_signal, &s_signal);
            inlet_new(&x->x_obj, &x->x_obj.ob_pd, &s_signal, &s_signal);
            x->num = 0;
    }
    inlet_new(&x->x_obj, &x->x_obj.ob_pd, &s_float, gensym("ft1"));
    return(x);
}

void operator_tilde_setup(void)
{
    operator_class = class_new(gensym("operator~"), (t_newmethod)operator_new, 0, sizeof(t_operator), 0, A_GIMME, 0);
    CLASS_MAINSIGNALIN(operator_class, t_operator, x_f);
    class_addmethod(operator_class, (t_method)operator_dsp, gensym("dsp"),
    A_CANT, 0);
    class_addmethod(operator_class, (t_method)operator_ft1,
        gensym("ft1"), A_FLOAT, 0);
}

