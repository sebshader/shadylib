#include "shadylib.h"
#include <string.h>

static t_class *list_relim_class;

typedef struct _list_relim
{
    t_object x_obj;
    t_symbol *x_s;
    char *x_buf;        /* for building symbols, only ever grows */
    size_t x_bufsize;
} t_list_relim;

static void *list_relim_new(t_symbol *s)
{
    t_list_relim *x = (t_list_relim *)pd_new(list_relim_class);
    outlet_new(&x->x_obj, &s_list);
    symbolinlet_new(&x->x_obj, &x->x_s);
    x->x_s = s;
    x->x_bufsize = MAXPDSTRING;
    x->x_buf = (char *)getbytes(x->x_bufsize);
    return (x);
}

static void list_relim_free(t_list_relim *x)
{
    freebytes(x->x_buf, x->x_bufsize);
}

    /* if "s" is only repetitions of the (nonempty) delimiter, returns it with
    one more in front, so that list-delim takes it as a symbol */
static t_symbol *list_relim_protect(t_list_relim *x, t_symbol *delim,
    t_symbol *s)
{
    const char *c = delim->s_name, *against = s->s_name;
    size_t strlength = strlen(c), alength = strlen(against), size;
    if (!alength) return s; /* nothing to protect */
    for (size_t k = 0; k < alength; k += strlength)
        if (strncmp(c, against + k, strlength) != 0) return s;
    size = strlength + alength + 1;
    if (size > x->x_bufsize) {
        char *buf = (char *)resizebytes(x->x_buf, x->x_bufsize, size);
        if (!buf) return s;
        x->x_buf = buf;
        x->x_bufsize = size;
    }
    memcpy(x->x_buf, c, strlength);
    memcpy(x->x_buf + strlength, against, alength + 1);
    return gensym(x->x_buf);
}

static void list_relim_list(t_list_relim *x, t_symbol* s,
    int argc, t_atom *argv)
{
    t_symbol *c = x->x_s;
    if (!*c->s_name) { /* an empty delimiter adds nothing */
        outlet_list(x->x_obj.ob_outlet, s, argc, argv);
        return;
    }
    t_atom *outv;
    SHADYLIB_ATOMS_ALLOCA(outv, argc);
    shadylib_atoms_copy(argc, argv, outv);
    for(int i = 0; i < argc; i++)
        if(outv[i].a_type == A_SYMBOL)
            outv[i].a_w.w_symbol =
                list_relim_protect(x, c, outv[i].a_w.w_symbol);
    outlet_list(x->x_obj.ob_outlet, s, argc, outv);
    SHADYLIB_ATOMS_FREEA(outv, argc);
}

static void list_relim_anything(t_list_relim *x, t_symbol *s,
    int argc, t_atom *argv)
{
    t_symbol *c = x->x_s, *outsym;
    if (!*c->s_name) {
        outlet_anything(x->x_obj.ob_outlet, s, argc, argv);
        return;
    }
    t_atom *outv;
    SHADYLIB_ATOMS_ALLOCA(outv, argc);
    shadylib_atoms_copy(argc, argv, outv);
    for(int i = 0; i < argc; i++)
        if(outv[i].a_type == A_SYMBOL)
            outv[i].a_w.w_symbol =
                list_relim_protect(x, c, outv[i].a_w.w_symbol);
    outsym = list_relim_protect(x, c, s);
    outlet_anything(x->x_obj.ob_outlet, outsym, argc, outv);
    SHADYLIB_ATOMS_FREEA(outv, argc);
}

void setup_list0x2drelim(void)
{
    list_relim_class = class_new(gensym("list-relim"),
        (t_newmethod)list_relim_new, (t_method)list_relim_free,
        sizeof(t_list_relim), 0, A_DEFSYM, 0);
    class_addlist(list_relim_class, list_relim_list);
    class_addanything(list_relim_class, list_relim_anything);
}
