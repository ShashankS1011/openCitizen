"""One coat on the existing double-shell Wyvern glazing.

Build with import_wyvern_refit.py --canopy-only. All coordinates below
are on the physical panes in ship metres. Dry glass skips the entire
weather branch. No post-process, screen UVs or scene-colour copies.
"""
from __future__ import annotations


CANOPY = r"""
float3 p = P * .01;
float3 axisY = cross(AxisZ,AxisX);
float3 eye = normalize(float3(dot(V,AxisX),dot(V,axisY),dot(V,AxisZ)));
float3 plane = cross(ddx(p),ddy(p));
float3 n = plane * rsqrt(max(dot(plane,plane),1.e-26));
float3 ray = reflect(-eye,n);
float3 an = abs(n);
float front = step(6.42,p.x);
float shell = 1.-front*smoothstep(.91,.984,an.x);
// The two front blanks meet at x=8.02 m. Their 16 mm cut faces are
// cemented together, so light crosses the join without another reflection.
float centre = step(an.y,.25);
float sl = abs(p.y);
float width = .78+.093333*(8.02-p.x)-.031667*max(0.,p.x-8.02);
float frame = max(0.,min(min(p.x-6.52,9.15-p.x),1.46-sl-.139*(p.x-6.6)));
float rail = min(frame,abs(width-sl));
float edge = max(.0, min(frame, lerp(rail,frame,.35)));
float2 slope = float2(p.y,(7.94-p.x)*.852+(p.z-1.58)*.518);
float2 side = float2(7.-p.x,p.z);
float2 uv = lerp(side, slope, centre*front);
float fp = max(length(ddx(uv)),length(ddy(uv)));
float clear = front*saturate((.018-fp)*64.);
float incidence = saturate(abs(dot(n,eye)));
float facing = 1.-incidence;
float grazing = facing*facing*facing;
float inside = Cabin.x;
// The 16 mm centre laminate and the turned-in shoulder laminates
// overlap at both long bonds. Reserve rays through a centre pane
// for its inside skin. This also keeps tint and precipitation single.
// Values in metres come from the two straight runs of c_top_r/l.
[branch] if (inside>.5 && front>.5 && an.y>.035)
{
    float2 h = p.xz - float2(8.02,1.564);
    // Intersect the camera ray with the centre glass without dividing.
    // The sign of projected X selects the slope on either side of the
    // cross-bond. A centre skin faces the eye only when d is negative.
    float qx = h.x*eye.z - h.y*eye.x;
    float2 section = qx<=0. ? float2(.78,.14)/1.12 : float2(.68,.14)/1.50;
    float d = eye.z + section.x*eye.x;
    float qy = p.y*d - eye.y*(h.y + section.x*h.x);
    float across = -.78*d + section.y*qx - abs(qy);
    float along = min(qx-1.12*d,-1.50*d-qx);
    shell *= 1.-step(.000003,min(across,along));
}
float day = Sky.z;
float veil = Sky.x * day;
float storm = Sky.y;
float reflection = dot(ray,SkyUp);
float sky = smoothstep(-.11,.08,reflection);
float horizon = 1.-smoothstep(.005,.26,abs(reflection));
float3 horizonTint = lerp(float3(.45,.65,.76),float3(.78,.83,.86),storm);
float3 zenith = lerp(float3(.044,.185,.42),float3(.27,.36,.45),storm);
float3 ground = float3(.066,.095,.097);
float3 env = lerp(ground,lerp(zenith,horizonTint,horizon),sky);
float sunDot = saturate(dot(ray,Sun));
float sunEdge = saturate(1.-55.*(1.-sunDot));
float solar = (sunEdge*sunEdge*8700.+smoothstep(.9981,.999997,sunDot)*52000.)*(1.-storm*.96);
float trim = front*(1.-smoothstep(.004,.056,frame));
float3 metal = lerp(float3(.064,.17,.235),float3(.36,.19,.067),trim);
float3 lamp = lerp(float3(.16,.68,1.),float3(1.,.065,.012),Cabin.z);
float3 skyLight = env*veil*(5150.-2070.*storm);
float3 glass = skyLight + float3(1.,.9,.71)*solar + metal*(184.+day*1240.);
float alpha = (.093+.41*grazing+.17*trim);
// The reflected ray is in ship coordinates. Solve the sphere hit in
// units of distance to the planet's centre so the small-scale pressure
// glass does not need any absolute world positions. The lit edge sinks
// with altitude and the sky falls away as the air column thins.
if (inside<.5 && Limb.y>.0)
{
    float offset = reflection+Limb.x;
    float blur = .011+.049*veil;
    float disc = 1.-smoothstep(-blur,blur,offset);
    float range = max(.0,-reflection-sqrt(max(.0,reflection*reflection-Limb.x*Limb.x)));
    float3 groundN = SkyUp+ray*range;
    groundN *= rsqrt(max(1.e-8,dot(groundN,groundN)));
    float light = saturate(dot(groundN,Sun));
    float airy = saturate(Limb.z);
    float fringe = airy*(1.-smoothstep(.001,.032+.126*veil,abs(offset)));
    float blue = saturate((.22+.76*reflection)*(1.-.77*storm));
    float3 haze = lerp(horizonTint,Vapour*float3(.39,.58,.7),blue);
    float skyDome = (.72+.18*reflection+.47*sunDot*sunDot)*(1.-.42*storm);
    float3 skyLux = haze*skyDome*veil*5150.;
    float3 landLux = BodyTint*(ground*.64+light*.54)*(4550.-1280.*storm);
    float3 shellLux = lerp(skyLux,landLux,disc);
    shellLux += Vapour*fringe*(910.*day+1660.*light);
    float3 ar = lerp(float3(.072,.157,.209),float3(.084,.33,.31),facing);
    glass = shellLux+ar*(26.+480.*day)+float3(1.,.9,.71)*solar*(1.-disc);
    // The laminating film is darkest around the ceramic bond. A fine
    // dot gradient masks the transition at macro distances. It fades to
    // its area average before the dots can alias at a distance.
    float dotFade = 1.-smoothstep(.001,.0036,fp);
    float2 cell = frac(uv*150.)-.5;
    float ink = 1.-smoothstep(.22,.34,length(cell));
    float frit = trim*(.41+.59*lerp(.25,ink,dotFade));
    float hard = front*(1.-smoothstep(.003,.018,frame));
    glass *= 1.-.962*max(hard,frit);
    alpha = .061+.075*facing+.475*grazing;
    alpha = lerp(alpha,.86,max(hard,frit));
}
// Inside, keep the sky visible down to starlight. Reflections are of the
// coaming and panel lighting, not another outside sky beyond the dash.
if (inside>.5)
{
    float2 deck = p.xy + ray.xy*((p.z-1.07)/max(.05,-ray.z));
    float2 contact = float2(deck.x-7.32,abs(deck.y)-.23);
    float instrument = 1.-smoothstep(.105,.21,max(abs(contact.x)*.63,abs(contact.y)));
    float railLight = (1.-smoothstep(.005,.038,abs(abs(deck.y)-.625)))
                    * smoothstep(7.4,7.72,deck.x)*(1.-smoothstep(8.08,8.3,deck.x));
    float lit = (instrument+.45*railLight)*smoothstep(.07,.17,-ray.z);
    glass = float3(.33,.52,.65)*(6.+veil*78.) + lamp*Cabin.y*(8.+1120.*lit);
    alpha = .004+.016*grazing+.12*trim;
}
float wet = Film.x;
float ice = Film.y;
float heat = Film.z;
[branch] if (clear>.0 && (wet+ice)>.0005)
{
    // Droplets deposit independently in two size bands. Runoff is
    // advected by the time integral of airflow plus gravity, with a
    // wet narrow tail trailing each bead. A frame-rate change or a
    // throttle cut never snaps the streaks back to old coordinates.
    float2 motion = lerp(float2(Flow.y-.5*Flow.z,Flow.z),Flow.xy,centre*front);
    float2 travel = lerp(float2(Track.y-.5*Track.z,Track.z),Track.xy,centre*front);
    float flow = length(motion);
    float2 along = motion/max(.0001,flow);
    float2 across = float2(along.y,-along.x);
    float heatFront = smoothstep(.15,.7,edge);
    float purge = smoothstep(.0,.23,heat-.52*(1.-heatFront));
    float sunlight = (.25+.75*max(dot(n,Sun)*sign(dot(n,SkyUp)),0.))*day;
    float luminosity = 85.+veil*2400.+sunlight*(4900.-3700.*storm);
    float water = wet*(1.-.93*purge);
    float wetMask = 0.;
    float glint = 0.;
    float dark = 0.;
    float trace = 0.;
    float cover = .0;
    // Upper reflections track the sky during a roll. Stretched beads
    // carry the same lighting frame as still drops on the same pane.
    float2 skyPole = lerp(float2(-SkyUp.x,SkyUp.z),
                         float2(SkyUp.y,dot(SkyUp.xz,float2(-.852,.518))),centre*front);
    skyPole /= max(.01,length(skyPole));
    float2 specPole = .48*skyPole+.23*float2(-skyPole.y,skyPole.x);
    [branch] if (water>.001)
    {
        // One cell per deposit. Radii in metres, softened over the
        // actual pixel footprint to avoid temporal sparkle on taxi.
        [unroll] for (int k=0;k<4;k++)
        {
            float size = k==0 ? .019 : (k==1 ? .042 : (k==2 ? .08 : .16));
            float2 g = uv/size;
            if (k>=2) g -= travel*(k==2 ? .75 : 1.)/size;
            float2 id = floor(g);
            // Runoff is periodic after 256 m of travel in each axis.
            if (k>=2)
            {
                float repeat = k==2 ? 2400. : 1600.;
                id = fmod(id+4.*repeat,repeat);
            }
            float3 h = frac(float3(id.xyx)*float3(.1031,.1030,.0973)+float(k)*.019);
            h += dot(h,h.yxz+33.33);
            h = frac((h.xxy+h.yxx)*h.zyx);
            float shift = k>=2 ? 0. : frac(Clock*(.27+.48*h.z)+h.x);
            float life = k>=2 ? smoothstep(.015,.11,flow) : smoothstep(.0,.052,shift)*(1.-smoothstep(.61,1.,shift));
            float enable = life*smoothstep(h.y-.11,h.y+.11,water);
            float2 delta = (frac(g)-.5-(k>=2 ? .54 : .61)*(h.xz-.5))*size;
            float radius = k==0 ? .00189 : (k==1 ? .00361 : (k==2 ? .00494 : .00587));
            radius *= (.64+.52*h.z);
            float2 d = k>=2 ? float2(dot(across,delta),dot(along,delta)) : delta;
            float tail = k>=2 ? smoothstep(.0,.86,flow) : .0;
            if (k==3) d.x += sin(114.*d.y+6.28*h.y)*.00147;
            d.y *= 1.-(k==3 ? .77 : .56)*tail;
            d.x += d.y*d.y*(h.x-.5)*26.;
            float aa = max(.00022,.47*fp);
            float distance = length(d);
            float patch = enable*(1.-smoothstep(radius-aa,radius+aa,distance))*min(1.,radius/aa);
            float2 normal = d / max(aa,radius);
            // Reflected sky on the upper lip, inverted lower caustic,
            // thin dark perimeter for readability against bright cloud.
            float2 dome = k>=2 ? across*normal.x+along*normal.y : normal;
            float ridge = smoothstep(.39,.83,distance/radius);
            float lower = smoothstep(.25,.73,-dot(dome,skyPole));
            float spec = saturate(1.-2.11*length(dome-specPole));
            glint += patch*(.013+.34*lower+1.25*spec*spec+.034*ridge);
            dark += patch*ridge*(.81-.28*lower);
            wetMask += patch;
            if (k>=2)
            {
                float trail = (1.-smoothstep(.00032,.00136+aa,abs(d.x)))*smoothstep(.0,.002,-d.y);
                trace += trail*enable*(.25+.75*tail)*(1.-smoothstep(.004,.009,-d.y));
            }
        }
    }

    float crystals = 0.;
    [branch] if (ice>.001)
    {
        // A varying freeze line grows off the cool frame. Rotate each
        // branching scale by sixty degrees and warp it with the last to
        // grow little overlapping fans on the rim of the ice.
        float2 frostCoord = uv*12.;
        float ripple = .0;
        float weight = .53;
        [unroll] for (int o=0;o<5;o++)
        {
            float2 id = floor(frostCoord);
            float2 t = frac(frostCoord);
            t = t*t*(3.-2.*t);
            float4 a = dot(id,float2(17.,127.)) + float4(.0,17.,127.,144.);
            a = frac(a*.1031);
            a *= a+31.32;
            a = frac(a*(a+19.19));
            float field = lerp(lerp(a.x,a.y,t.x),lerp(a.z,a.w,t.x),t.y);
            ripple += weight*field;
            float vein = 1.-smoothstep(.017,.128,abs(field-.46));
            crystals += vein*(.088+float(o)*.079);
            frostCoord = float2(2.615*dot(frostCoord,float2(.5,.8660254)),
                                1.707*dot(frostCoord,float2(-.8660254,.5))) + field*.8;
            weight *= .57;
        }
        crystals = saturate(crystals);
        float nearRail = lerp(frame,edge,.73);
        float cut = ice*.27 - nearRail*(1.+.91*purge)+(ripple-.57)*.316;
        float growth = smoothstep(-.021,.039,cut+crystals*.066);
        cover = growth*smoothstep(.001,.19,ice)*(1.-.99*purge);
        cover *= (.56+.34*ripple+.19*crystals);
    }
    // Alpha-over in pre-multiplied light, including dark droplets.
    // Convert to straight alpha once at the output pin.
    float marks = saturate((wetMask*.254+dark*.68+trace*.21)*clear);
    float3 sheen = float3(.79,.9,1.)*luminosity*(glint*1.14+trace*.063)*clear;
    float3 c = glass*alpha*(1.-marks) + sheen;
    alpha = alpha + marks*(1.-alpha);
    float frost = saturate(cover*.85*clear);
    float3 snow = float3(.65,.79,.91)*(.51+.32*crystals)*luminosity;
    c = lerp(c,snow,frost);
    alpha = alpha + frost*(1.-alpha);
    glass = c/max(alpha,.0005);
}
// The laminate was cut around the pilot's design eye. Using this fixed
// point for the field gradient keeps it attached to the windscreen while
// looking around, transferring chairs or viewing through the glass.
[branch] if (Visor.z>.5 && front>.5)
{
    float3 fieldRay = normalize(p-float3(7.,0.,1.32));
    float upper = smoothstep(-.16,.32,fieldRay.z);
    float sunMask = smoothstep(.957,.997,dot(-eye,Sun))*Visor.y*inside;
    float density = Visor.x*(.044+.404*upper+.204*sunMask);
    density *= lerp(.204,1.,inside);
    // Continuous laminate in the forward field. The exterior frit is
    // confined to the bonded perimeter, outside the pilot's sightline.
    // A narrow pair of copper contacts on the cool side of the gasket.
    // Through most of the forward field only the blue-green film shows.
    float traceAA = max(.00023,fp*.47);
    float gap = min(abs(frame-.024),abs(frame-.030));
    float contact = (1.-smoothstep(.0011-traceAA,.0011+traceAA,gap))*min(1.,.0011/traceAA);
    contact *= inside*clear;
    float3 colour = lerp(float3(.042,.168,.231),float3(.035,.131,.132),upper);
    float3 treated = colour*(1.75+veil*(142.-94.*storm));
    float3 coat = lerp(glass*alpha,treated,density);
    alpha += density*(1.-alpha);
    float3 bus = float3(.991,.437,.114)*(1.5+32.*heat+veil*340.);
    coat = lerp(coat,bus,contact*.47);
    alpha += (contact*.47)*(1.-alpha);
    glass = coat/max(alpha,.0005);
}
Alpha = alpha*shell;
return glass;
"""


def build(folder):
    import unreal
    import build_content as tools

    material, path = tools.material_asset(folder, "M_WyvernCanopy")
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    # The actual windscreen has an outer skin and a reverse-wound inner
    # skin. One-sided blending resolves each camera ray exactly once.
    material.set_editor_property("two_sided", False)

    def triple(name, rgb, line):
        param = tools.expr(material, unreal.MaterialExpressionVectorParameter, -1080, line*145)
        param.set_editor_property("parameter_name", name)
        param.set_editor_property("default_value", unreal.LinearColor(*rgb, 1.))
        return name, param, ""

    position = tools.expr(material, unreal.MaterialExpressionPreSkinnedPosition, -1350, -420)
    local = tools.expr(material, unreal.MaterialExpressionVertexInterpolator, -1080, -420)
    tools.connect(position, "", local, "VS")
    kind = unreal.CustomMaterialOutputType
    node = tools.custom_node(material, CANOPY, kind.CMOT_FLOAT3,
                             [("P",local,""),
                              ("V",tools.expr(material,unreal.MaterialExpressionCameraVectorWS,-1080,-278),""),
                              ("Clock",tools.expr(material,unreal.MaterialExpressionTime,-1080,-145),""),
                              triple("AxisX", (1.,0.,0.),0),
                              triple("AxisZ", (0.,0.,1.),1),
                              triple("SkyUp", (0.,0.,1.),2),
                              triple("Sun", (.6,0.,.8),3),
                              triple("Sky", (1.,.15,.8),4),
                              triple("Cabin", (0.,1.,0.),5),
                              triple("Film", (0.,0.,0.),6),
                              triple("Track", (0.,0.,0.),7),
                              triple("Flow", (0.,-.15,-.18),8),
                              triple("Limb", (.0,1.,1.),9),
                              triple("BodyTint", (.26,.42,.44),10),
                              triple("Vapour", (.35,.62,1.),11),
                              triple("Visor", (.0,.0,.0),12)], -520, 300,
                             extra_outputs=(("Alpha", kind.CMOT_FLOAT1),))
    tools.connect_property(node,"",unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    tools.connect_property(node,"Alpha",unreal.MaterialProperty.MP_OPACITY)
    tools.finish(material,path)
    unreal.log(f"[Wyvern Refit] Saved {path}")
