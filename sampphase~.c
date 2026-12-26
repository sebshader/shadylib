#include "shadylib.h"
/* modified from pd source */
/* in the style of R. Hoeldrich (ICMC 1995 Banff) */

/* -------------------------- sampphase~ ------------------------------ */
static t_class *sampphase_class;

/* the phase step for a held frequency: a hair longer going up and shorter going
down, so that rounding doesn't put a wrap on the wrong sample. 0 stays 0 */
static inline double sampphase_step(t_sample samp, double conv)
{
    double inc = samp*conv;
    return inc + fabs(inc)*1e-10;
}

typedef struct _sampphase
{
    t_object x_obj;
    int x_samptrue;
    double x_phase;
    double x_conv;
    t_sample x_held;
    t_float x_f;      /* scalar frequency */
} t_sampphase;

static void *sampphase_new(t_floatarg f, t_floatarg t)
{
    t_sampphase *x = (t_sampphase *)pd_new(sampphase_class);
    x->x_samptrue = (t == 0.f);
    x->x_f = f;
    x->x_held = f;
    inlet_new(&x->x_obj, &x->x_obj.ob_pd, &s_float, gensym("ft1"));
    x->x_phase = 0.0;
    outlet_new(&x->x_obj, &s_signal);
    outlet_new(&x->x_obj, &s_signal);
    return (x);
}

static t_int *sampphase_perform(t_int *w)
{
    t_sampphase *x = (t_sampphase *)(w[1]);
    t_sample *in = (t_sample *)(w[2]);
    t_sample *out1 = (t_sample *)(w[3]);
    t_sample *out2 = (t_sample *)(w[4]);
    int n = (int)(w[5]);
    int hold = x->x_samptrue; /* "bool" is a keyword in C23 */
    if (hold) {
        t_sample samp = x->x_held;
        double phase = x->x_phase, conv = x->x_conv;
        double inc = sampphase_step(samp, conv);
        int i;
        for (i = 0; i < n; i++) {
            t_sample freq = in[i];
            int wrapped = !(phase >= 0 && phase < 1);
            if (__builtin_expect(wrapped || (samp == 0.f && freq != 0.f), 0)) {
                if (wrapped) {
                    phase -= floor(phase);
                    /* NaN, or a tiny negative phase rounded up to 1 */
                    if (!(phase < 1)) phase = 0;
                }
                samp = freq;
                inc = sampphase_step(samp, conv);
            }
            out1[i] = phase;
            out2[i] = samp;
            phase += inc;
        }
        x->x_held = samp;
        /* a wrap made by the last sample stays in the phase, for the next block */
        x->x_phase = phase;
    } else {
        union shadylib_tabfudge tf;
        float conv = x->x_conv;
        double dphase = x->x_phase + (double)SHADYLIB_UNITBIT32;
        tf.tf_d = dphase;
        while (n--) {
            tf.tf_i[SHADYLIB_HIOFFSET] = SHADYLIB_NORMHIPART;
            dphase += *in * conv;
            *out2++ = *in++;
            *out1++ = tf.tf_d - SHADYLIB_UNITBIT32;
            tf.tf_d = dphase;
        }
        tf.tf_i[SHADYLIB_HIOFFSET] = SHADYLIB_NORMHIPART;
        x->x_phase = tf.tf_d - SHADYLIB_UNITBIT32;
    }
    return (w+6);
}

static void sampphase_dsp(t_sampphase *x, t_signal **sp)
{
    x->x_conv = 1./sp[0]->s_sr;
    dsp_add(sampphase_perform, 5, x, sp[0]->s_vec, sp[1]->s_vec, sp[2]->s_vec, sp[0]->s_n);
}

static void sampphase_ft1(t_sampphase *x, t_float f)
{
    x->x_phase = f;
}

static void sampphase_hold(t_sampphase *x, t_float f)
{
    x->x_samptrue = (f != 0.f);
}

void sampphase_tilde_setup(void)
{
    sampphase_class = class_new(gensym("sampphase~"), (t_newmethod)sampphase_new, 0, sizeof(t_sampphase), 0, A_DEFFLOAT, A_DEFFLOAT, 0);
    CLASS_MAINSIGNALIN(sampphase_class, t_sampphase, x_f);
    class_addmethod(sampphase_class, (t_method)sampphase_dsp, gensym("dsp"),
    A_CANT, 0);
    class_addmethod(sampphase_class, (t_method)sampphase_ft1,
        gensym("ft1"), A_FLOAT, 0);
    class_addmethod(sampphase_class, (t_method)sampphase_hold,
        gensym("hold"), A_FLOAT, 0);
    shadylib_checkalign();
}
