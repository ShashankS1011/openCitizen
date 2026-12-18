#pragma once
#include "GroundAir.h"
#include <cmath>
#include <initializer_list>

// CPU envelope for a single native, square-pixel, perspective optical probe.
// Evaluated in double precision on the final mesh, including edge skirts.
// Distances below are metres. No camera number, reference origin or seed.
namespace ground_plateau
{
    struct Point { double X=0.,Y=0.,Z=0.; };
    inline double dot(Point A,Point B){return A.X*B.X+A.Y*B.Y+A.Z*B.Z;}
    inline Point cross(Point A,Point B){return {A.Y*B.Z-A.Z*B.Y,A.Z*B.X-A.X*B.Z,A.X*B.Y-A.Y*B.X};}
    inline Point sub(Point A,Point B){return {A.X-B.X,A.Y-B.Y,A.Z-B.Z};}
    inline double length(Point A){return std::sqrt(dot(A,A));}
    inline double min2(double A,double B){return A<B ? A : B;}
    inline double max2(double A,double B){return A>B ? A : B;}
    struct Lens
    {
        Point Eye;
        int W=0,H=0;
        double Focal=0.,Longest=0.;
        bool valid() const {return Focal>0.;}
    };

    template<class Vector>
    Lens make(const Vector& EyeCM,double Tx,double Ty,int W,int H)
    {
        if (!(W>=960 && W<=3840 && H>=540 && H<=2160 &&
              Tx>=.5 && Tx<=1.21 && Ty>=.28 && Ty<=1. && std::abs(Tx*H-Ty*W)<1.e-4)) { return {}; }
        const double F=.5*W/Tx;
        if (!(F>=510. && F<=1960.)) { return {}; }
        const double X=.5*W+4.,Y=.5*H+4.; // one quad plus jitter
        return {{.01*EyeCM.X,.01*EyeCM.Y,.01*EyeCM.Z},W,H,F,std::sqrt(F*F+X*X+Y*Y)};
    }

    struct Scope
    {
        Lens View;
        double Radius=0.;
        Point Centre{};
        double Inner2=1.,Outer2=0.; // empty by default

        // For the rest of the patch lifetime, discard the triangle-plane
        // cosine advantage. CosUpper <= 1 for every orientation. Every
        // point stays within the known mesh sphere including edge skirts,
        // so a second inexpensive gate can certify any new eye position.
        void bind(Point CentreM,double MeshRadius,bool bBench)
        {
            Centre=CentreM;
            const double F=View.Longest+.002;
            const double Ratio=(View.Focal-.001)/F;
            const double MinPixel=bBench ? .047 : .284;
            const double MinPhysical=MinPixel*F/min2(std::sqrt(Ratio),2.5*Ratio);
            const double MinDistance=max2(275.,275.*(View.Focal+.001)/994.);
            const double R=MeshRadius+.09;
            const double Inner=R+max2(MinDistance,MinPhysical);
            const double Outer=(bBench ? 1100. : 4500.)-R;
            Inner2=Inner*Inner;
            Outer2=Outer>Inner ? Outer*Outer : 0.;
        }

        bool covers(const Lens& Next) const
        {
            if (!(Next.valid() && Next.W==View.W && Next.H==View.H &&
                  std::abs(Next.Focal-View.Focal)<.001)) { return false; }
            const Point D=sub(View.Eye,Next.Eye);
            if (dot(D,D)<=Radius*Radius) { return true; }
            const Point P=sub(Centre,Next.Eye);
            const double R2=dot(P,P);
            return R2>=Inner2 && R2<=Outer2;
        }
    };

    // For a pixel ray q=(x,y,f), n the triangle normal and k the
    // signed distance to the plane, P=k*q/(n.q). The area differential
    // is length(P)^2*f / (length(q)^2 * abs(n.q)), and area / longest
    // edge is at least length(P)*f/(length(q)^2). Taking absolute
    // plane distance over the full eye envelope also covers edge skirts.
    template<class PatchType>
    bool permits(const PatchType& P,const Scope& Window,bool bBench,double* RadiusOut=nullptr)
    {
        const auto& L=Window.View;
        const int Count=P.Vertices.Num(),N=P.Triangles.Num();
        if (!(L.valid() && Window.Radius>=0. && Count>=3 && N>=3 && N%3==0)) {return false;}
        const double Margin=Window.Radius+.08; // position rounding, centimetre gate
        const double Limit=max2(275.,275.*L.Focal/994.);
        const Point Offset={.01*P.OriginCm.X-L.Eye.X,.01*P.OriginCm.Y-L.Eye.Y,.01*P.OriginCm.Z-L.Eye.Z};
        const auto V=[&](int I){
            const auto& X=P.Vertices[I];
            return Point{Offset.X+.01*X.X,Offset.Y+.01*X.Y,Offset.Z+.01*X.Z};
        };
        // First check the entire mesh including skirts. The sphere is
        // conservative for every face and every camera in the envelope.
        double Bound2=0.;
        for (int I=0; I<Count; ++I)
        {
            const double R=P.Vertices[I].SizeSquared()*.0001;
            if (!(R>=0.)) {return false;}
            Bound2=max2(Bound2,R);
        }
        if (RadiusOut) { *RadiusOut=std::sqrt(Bound2); }
        const double Far=length(Offset)+std::sqrt(Bound2)+Margin;
        if (!(length(Offset)-std::sqrt(Bound2)-Margin>=Limit && Far<=(bBench ? 1100. : 4500.))) {return false;}
        for(int I=0;I<N;I+=3)
        {
            const int J=P.Triangles[I],K=P.Triangles[I+1],M=P.Triangles[I+2];
            if (J<0 || K<0 || M<0 || J>=Count || K>=Count || M>=Count) {return false;}
            const Point A=V(J),B=V(K),C=V(M);
            const Point U=sub(B,A),W=sub(C,A),Nrm=cross(U,W);
            const double Longest=max2(length(U),max2(length(W),length(sub(B,C))));
            const double Area=length(Nrm);
            if (!(Longest<=220. && Area>.01*Longest && Area>1.e-5)) {return false;}
            const double Plane=std::abs(dot(Nrm,A))/Area;
            // Lower distance from the closest point on the AABB. Each
            // vertex can be closest on different axes, independent of sign.
            const auto Nearest=[](double X,double Y,double Z){
                return max2(0.,max2(min2(X,min2(Y,Z)),-max2(X,max2(Y,Z))));
            };
            const Point Near={Nearest(A.X,B.X,C.X),Nearest(A.Y,B.Y,C.Y),Nearest(A.Z,B.Z,C.Z)};
            const double D=length(Near)-Margin;
            // Lower bound on the limiting physical pixel footprint. A
            // nearly edge-on edge skirt can straddle the eye plane in a
            // neighbouring helper lane even though its *visible* sample
            // is metres per pixel. Only promote the survey where the
            // actual projection supports it, independent of helper lanes.
            const double Necessary=bBench ? .047 : .284;
            const double Ratio=L.Focal/L.Longest;
            const double CosUpper=min2(1.,(Plane+Margin)/D);
            const double Tangent=D/L.Longest*min2(std::sqrt(Ratio/CosUpper),2.5*Ratio);
            if (!(Tangent>=Necessary)) {return false;}
        }
        return true;
    }

    enum class Use : unsigned char { Parent, Wide, Bench };

    template<class PatchType>
    Use choose(const PatchType& P,ground_inland::Kind Kind,const Lens& View,Scope& Valid)
    {
        if (!View.valid()) { return Use::Parent; }
        auto Eye=P.OriginCm;
        Eye.X=View.Eye.X*100.; Eye.Y=View.Eye.Y*100.; Eye.Z=View.Eye.Z*100.;
        const auto Choice=ground_air::choose(P,Kind,Eye,0.,true);
        const bool bBench=Choice==ground_air::Choice::Field;
        if (!bBench && Choice!=ground_air::Choice::Blend) { return Use::Parent; }
        for(double Radius:{24.,8.,2.,.2})
        {
            const Scope Trial{View,Radius};
            double MeshRadius=0.;
            if (permits(P,Trial,bBench,&MeshRadius))
            {
                Valid=Trial;
                Valid.bind({.01*P.OriginCm.X,.01*P.OriginCm.Y,.01*P.OriginCm.Z},MeshRadius,bBench);
                return bBench ? Use::Bench : Use::Wide;
            }
        }
        return Use::Parent;
    }
}
