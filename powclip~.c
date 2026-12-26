#include "shadylib.h"
#include <math.h>

static t_class *powclip_class, *scalarpowclip_class;

/*
takes the antiderivative of the function 1-x^(f-1), with f
re-paramaterized as 1/input, so the antiderivative function is
(x-fx^(1/f))/(1-f) in order to keep it from 0 to 1.
when we use l'hopital's on this for the case f = 1 we get
x - xlnx

With t = (1/f - 1)ln(x), that is x - x ln(x) (e^t - 1)/t. Written this way
nothing cancels when f is close to 1, so single precision is enough, and
f >= 1 is just t = 0
*/
#define BIGEXPONENT ((t_sample)1e30)

/* c = 1/f - 1; huge for f <= 0, which leaves x as it is */
static inline t_sample powclip_exponent(t_sample f) {
    t_sample c = 1/f - 1;
    c = shadylib_min(c, BIGEXPONENT);
    c = f > 0 ? c : BIGEXPONENT;
    return f >= 1 ? 0 : c;
}

/* the curve, for x from 0 to 1 */
static inline t_sample powclip_curve(t_sample x, t_sample c) {
    t_sample lnx = shadylib_log(x);
    t_sample y = x - x*lnx*shadylib_exprel(c*lnx);
    return shadylib_min(y, (t_sample)1);
}

typedef struct _powclip
{
    t_object x_obj;
    t_float x_f;
} t_powclip;

typedef struct _scalarpowclip
{
    t_object x_obj;
    t_float x_f;
    t_float x_g;            /* inlet value */
} t_scalarpowclip;

static void *powclip_new(t_symbol* SHADYLIB_UNUSED(s), int argc, t_atom *argv)
{
    if (argc > 1) post("powclip~: extra arguments ignored");
    if (argc)
    {
        t_scalarpowclip *x = (t_scalarpowclip *)pd_new(scalarpowclip_class);
        floatinlet_new(&x->x_obj, &x->x_g);
        x->x_g = atom_getfloatarg(0, argc, argv);
        outlet_new(&x->x_obj, &s_signal);
        x->x_f = 0.f;
        return (x);
    }
    else
    {
        t_powclip *x = (t_powclip *)pd_new(powclip_class);
        inlet_new(&x->x_obj, &x->x_obj.ob_pd, &s_signal, &s_signal);
        outlet_new(&x->x_obj, &s_signal);
        x->x_f = 0.f;
        return (x);
    }
}

t_int *powclip_perform(t_int *w)
{
    t_sample *in1 = (t_sample *)(w[1]);
    t_sample *in2 = (t_sample *)(w[2]);
    t_sample *out = (t_sample *)(w[3]);
    int n = (int)(w[4]);
    int i;
    SHADYLIB_VECTORIZE
    for (i = 0; i < n; i++) {
        t_sample tin = in1[i];
        t_sample abstin = shadylib_pdfloat_abs(tin);
        abstin = shadylib_min(abstin, (t_sample)1);
        out[i] = shadylib_copysign(
            powclip_curve(abstin, powclip_exponent(in2[i])), tin);
    }
    return (w+5);
}

t_int *scalarpowclip_perform(t_int *w)
{
    t_sample *in = (t_sample *)(w[1]);
    t_float f = *(t_float *)(w[2]);
    t_sample *out = (t_sample *)(w[3]);
    int n = (int)(w[4]);
    int i;
    if(f <= 0.f) {
        SHADYLIB_VECTORIZE
        for (i = 0; i < n; i++)
            out[i] = shadylib_clamp(in[i], (t_sample)-1, (t_sample)1);
    } else if(f >= 1.f) {
        /* t is 0, so there's no exponential to work out */
        SHADYLIB_VECTORIZE
        for (i = 0; i < n; i++) {
            t_sample tin = in[i], y;
            t_sample abstin = shadylib_pdfloat_abs(tin);
            abstin = shadylib_min(abstin, (t_sample)1);
            y = abstin - abstin*shadylib_log(abstin);
            out[i] = shadylib_copysign(shadylib_min(y, (t_sample)1), tin);
        }
    } else {
        t_sample c = powclip_exponent(f);
        SHADYLIB_VECTORIZE
        for (i = 0; i < n; i++) {
            t_sample tin = in[i];
            t_sample abstin = shadylib_pdfloat_abs(tin);
            abstin = shadylib_min(abstin, (t_sample)1);
            out[i] = shadylib_copysign(powclip_curve(abstin, c), tin);
        }
    }
    return (w+5);
}

static void powclip_dsp(t_powclip* SHADYLIB_UNUSED(x), t_signal **sp)
{
    dsp_add(powclip_perform, 4, sp[0]->s_vec, sp[1]->s_vec,
        sp[2]->s_vec, sp[0]->s_n);
}

static void scalarpowclip_dsp(t_scalarpowclip *x, t_signal **sp)
{
    dsp_add(scalarpowclip_perform, 4, sp[0]->s_vec, &x->x_g, sp[1]->s_vec,
        sp[0]->s_n);
}

void powclip_tilde_setup(void)
{
    powclip_class = class_new(gensym("powclip~"), (t_newmethod)powclip_new, 0,
        sizeof(t_powclip), 0, A_GIMME, 0);
    class_addmethod(powclip_class, (t_method)powclip_dsp, gensym("dsp"), A_CANT, 0);
    CLASS_MAINSIGNALIN(powclip_class, t_powclip, x_f);
    scalarpowclip_class = class_new(gensym("powclip~"), 0, 0,
        sizeof(t_scalarpowclip), 0, 0);
    CLASS_MAINSIGNALIN(scalarpowclip_class, t_scalarpowclip, x_f);
    class_addmethod(scalarpowclip_class, (t_method)scalarpowclip_dsp,
        gensym("dsp"), A_CANT, 0);
}
