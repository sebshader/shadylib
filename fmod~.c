#include <math.h>
#include "shadylib.h"

typedef struct fmod
{
    t_object x_obj;
    t_float x_f;
    t_float x_g;
} t_fmod;

t_class *sigfmod_class;

static void *sigfmod_new(t_floatarg mod)
{
    t_fmod *x = (t_fmod *)pd_new(sigfmod_class);
    floatinlet_new(&x->x_obj, &x->x_g);
    outlet_new(&x->x_obj, &s_signal);
    x->x_f = 0;
    if(mod == 0) mod = 1;
    x->x_g = mod;
    return (x);
}

static t_int *sigfmod_perform(t_int *w)
{
    t_sample *in = (t_sample *)(w[1]);
    t_float f = *(t_float *)(w[2]);
    t_sample *out = (t_sample *)(w[3]);
    int n = (int)(w[4]);
    int i;
    /* as with the creation argument (and [mod]), 0 means 1, not NaN */
    if(f == 0.f) f = 1.f;
#if PD_FLOATSIZE == 64
    for (i = 0; i < n; i++) out[i] = fmod(in[i], f);
#else
    /* In double, x - q*f is exact for floats while the quotient q is below
    2^28, so this gives what fmodf() does, without the call. Bigger ratios, and
    an infinite divisor, are left to fmodf() */
    t_sample biggest = 0;
    for (i = 0; i < n; i++) {
        t_sample a = fabsf(in[i]);
        biggest = shadylib_max(a, biggest);
    }
    double div = f, size = fabs(div), recip = 1.0/div;
    if (size < 1e30 && biggest < size*268435456.0) {
        SHADYLIB_VECTORIZE
        for (i = 0; i < n; i++) {
            double x = in[i];
            double r = x - (double)(int)(x*recip)*div;
            double step = copysign(size, x);
            /* in case the quotient was rounded across a whole number */
            r = r*x < 0 ? r + step : r;
            r = fabs(r) >= size ? r - step : r;
            out[i] = r;
        }
    } else for (i = 0; i < n; i++) out[i] = fmodf(in[i], f);
#endif
    return (w + 5);
}

static void sigfmod_dsp(t_fmod *x, t_signal **sp)
{
    dsp_add(sigfmod_perform, 4, sp[0]->s_vec, &x->x_g,
            sp[1]->s_vec, sp[0]->s_n);
}

void fmod_tilde_setup(void)
{
    sigfmod_class = class_new(gensym("fmod~"), (t_newmethod)sigfmod_new, 0,
        sizeof(t_fmod), 0, A_DEFFLOAT, 0);
    CLASS_MAINSIGNALIN(sigfmod_class, t_fmod, x_f);
    class_addmethod(sigfmod_class, (t_method)sigfmod_dsp, gensym("dsp"), A_CANT, 0);
}