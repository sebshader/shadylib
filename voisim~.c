#include "shadylib.h"
#include <math.h>
/* the states are worked out one sample at a time, then a chunk of the output
several at a time */
#define VOSIM_CHUNK 64

static t_class *vosim_class;

typedef struct _vosim {
    t_object x_obj;
    t_float x_f;
    double x_outphase; /* inner and outer frequency and phase */
    double x_inphase;
    float x_outfreq;
    float x_infreq;
    float duty; /* duty cycle */
    float decay; /* decay coefficient */
    float curdec; /* current decay coefficient */
    float amp; /* of the current pulse: curdec, faded if it barely fits */
    int trans; /* we are transitioning phase */
    float x_conv; /* val to multiply freq by */
} t_vosim;

static t_int *vosim_perform(t_int *w) {
    t_vosim *x = (t_vosim *)(w[1]);
    t_sample *in = (t_sample *)(w[2]);
    t_sample *cen = (t_sample *)(w[3]);
    t_sample *out = (t_sample *)(w[4]);
    int n = (int)(w[5]);
    int caster;
    t_sample phsinc;
    float decay = x->decay;
    float duty = x->duty;
    float curdec = x->curdec;
    float amp = x->amp;
    float conv = x->x_conv;
    double inphase = x->x_inphase;
    double outphase = x->x_outphase, since, start, room;
    float infreq = x->x_infreq;
    float outfreq = x->x_outfreq;
    /* half of each inner phase, and its amplitude */
    float phases[VOSIM_CHUNK], amps[VOSIM_CHUNK];
    int done, i;

    for(done = 0; done < n; done += VOSIM_CHUNK) {
        int k = shadylib_min(n - done, VOSIM_CHUNK);
        for(i = 0; i < k; i++) {
            if(outphase >= 1.) {
                curdec = amp = 1;
                caster = outphase;
                outphase = outphase - caster;
                /* how many samples ago the period really started */
                since = outfreq > 0.f ? shadylib_min(outphase/outfreq, 1.) : 0.;
                /* limit to Nyquist, so that the phases can always be wrapped */
                outfreq = shadylib_clamp(*in * conv, 0.f, 0.5f);
                infreq = shadylib_clamp(*cen * conv, outfreq, 0.5f);
                /* the first pulse is that far along already */
                inphase = since * infreq;
            } else if (inphase >= 1.) {
                caster = inphase;
                inphase = inphase - caster;
                /* where in the period this pulse really started */
                start = outphase - inphase * outfreq/infreq;
                outfreq = shadylib_clamp(*in * conv, 0.f, 0.5f);
                infreq = shadylib_clamp(*cen * conv, outfreq, 0.5f);
                phsinc = outfreq/infreq;
                /* room left before the latest start that fits */
                room = shadylib_min(1.f - phsinc, duty) - start;
                curdec *= shadylib_clamp(decay, -1.f, 1.f);
                if(PD_BIGORSMALL(curdec)) curdec = 0.f;
                /* a little fading of a pulse that barely fits */
                amp = room < 0. ? 0.f : curdec * shadylib_min(room/phsinc, 1.);
            } else if (outfreq == 0.f || amp == 0.f || outfreq == infreq) {
                outfreq = shadylib_clamp(*in * conv, 0.f, 0.5f);
                infreq = shadylib_clamp(*cen * conv, outfreq, 0.5f);
            }
            phases[i] = 0.5*inphase;
            amps[i] = amp;
            outphase += outfreq;
            inphase += infreq;
            in++;
            cen++;
        }
        /* sine squared */
        SHADYLIB_VECTORIZE
        for(i = 0; i < k; i++) {
            float s = shadylib_sin2pi_reduced(phases[i]);
            out[done + i] = s*s*amps[i];
        }
    }
    x->curdec = curdec;
    x->amp = amp;
    x->x_inphase = inphase;
    x->x_outphase = outphase;
    x->x_infreq = infreq;
    x->x_outfreq = outfreq;
    return(w + 6);
}

static void vosim_dsp(t_vosim *x, t_signal **sp) {
    float oldconv = x->x_conv;
    float newconv = 1./sp[0]->s_sr;
    if(oldconv != newconv) {
        float oldofreq = x->x_outfreq, oldifreq = x->x_infreq;
        x->x_conv = newconv;
        x->x_outfreq = (oldofreq/oldconv)*newconv;
        x->x_infreq = (oldifreq/oldconv)*newconv;
    }
    dsp_add(vosim_perform, 5, x, sp[0]->s_vec, sp[1]->s_vec, sp[2]->s_vec,
        sp[0]->s_n);
}

static void vosim_reset(t_vosim *x)
{
    x->x_outphase = 0.0;
    x->x_inphase = 0.0;
    x->curdec = 1.0;
    x->amp = 1.0;
    x->x_infreq = 0;
    x->x_outfreq = 0;
}

/* args: frequency, center freq., duty cycle, decay */
static void *vosim_new(t_symbol* SHADYLIB_UNUSED(s), int argc, t_atom *argv) {
    t_vosim *x = (t_vosim *)pd_new(vosim_class);
    x->x_f = 0.0;
    x->x_conv = 1.0;
    signalinlet_new(&x->x_obj, atom_getfloatarg(2, argc, argv));
    x->decay = atom_getfloatarg(0, argc, argv);
    if(argc > 1) x->duty = atom_getfloatarg(1, argc, argv);
    else x->duty = 1;
    vosim_reset(x);
    floatinlet_new(&x->x_obj, &x->decay);
    floatinlet_new(&x->x_obj, &x->duty);
    outlet_new(&x->x_obj, &s_signal);
    return(x);
}

void voisim_tilde_setup(void)
{
    vosim_class = class_new(gensym("voisim~"),
        (t_newmethod)vosim_new, 0,
        sizeof(t_vosim), 0, A_GIMME, 0);
    CLASS_MAINSIGNALIN(vosim_class, t_vosim, x_f);
    class_addmethod(vosim_class, (t_method)vosim_dsp,
        gensym("dsp"), A_CANT, 0);
    class_addmethod(vosim_class, (t_method)vosim_reset,
        gensym("reset"), 0);
}
