"""Exercise the menu's actual vector drawing with a strict CPU canvas.

Estimate type width conservatively as in SpacePaint's Slate fallback. Exact text
rasterization and colour grading still require a built game.
"""
import unittest
from Tools.tests.test_arcade_card import native

CANVAS=r"""
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>
#define TEXT(X) X
#define UE_ARRAY_COUNT(X) std::size(X)
using int32=int;
using TCHAR=char;
struct FMath {
    static float Cos(float X) { return std::cos(X); }
    static float Sin(float X) { return std::sin(X); }
    static float Min(float X,float Y) { return std::min(X,Y); }
    static float Max(float X,float Y) { return std::max(X,Y); }
};
struct FString {
    std::string Data;
    FString(const char* Text):Data(Text) {}
    static FString Printf(const char* Format,int Value) {
        char Temp[64];
        std::snprintf(Temp,sizeof(Temp),Format,Value);
        return Temp;
    }
    static FString FromInt(int I) { return Printf("%d",I); }
};
struct FLinearColor {float R,G,B;};
using C=FLinearColor;
struct FSpacePaint {
    enum EAlign {Left,Centre,Right};
    enum EStyle {Bold,Regular};
    float W,H;
    mutable int Marks=0;
    struct Box {float X,Y,U,V;};
    mutable std::vector<Box> Words;
    void Bounds(float X,float Y,float U,float V) const {
        assert(X>=11.99f && Y>=17.99f && U<=12.01f+W && V<=18.01f+H);
        assert(X<=U && Y<=V);
        ++Marks;
    }
    float Measure(const FString& S,float Size,EStyle) const {return S.Data.size()*Size*.55f;}
    void Text(const FString& S,float X,float Y,float Size,C,EAlign Align,EStyle Face) const {
        assert(!S.Data.empty());
        const float Span=Measure(S,Size,Face);
        X-=Span*(Align==Left ? 0.f : Align==Centre ? .5f : 1.f);
        const float U=X+Span,V=Y+1.133f*Size;
        Bounds(X,Y,U,V);
        for(const auto& B:Words) {
            assert(B.U<=X || B.X>=U || B.V<=Y || B.Y>=V);
        }
        Words.push_back({X,Y,U,V});
    }
    void Rect(float X,float Y,float Width,float Height,C) const {Bounds(X,Y,X+Width,Y+Height);}
    void Frame(float X,float Y,float Width,float Height,C,float) const {Bounds(X,Y,X+Width,Y+Height);}
    void Disc(float X,float Y,float R,C) const {Bounds(X-R,Y-R,X+R,Y+R);}
    void Line(float X,float Y,float U,float V,C,float) const {
        Bounds(std::min(X,U),std::min(Y,V),std::max(X,U),std::max(Y,V));
    }
};
#include "SpaceArcadePrints.cpp"
"""

CHECK=r"""
int main() {
    using Card=FSpaceArcadeCard;
    const int Match[]={1,2,0,2,0,1};
    for(auto Size:{std::pair(272,530),std::pair(468,536),std::pair(574,462)}) {
        for(int Count=0;Count<7;++Count) {
            Card Visitor;
            for(int I=0;I<Count;++I) {Visitor.Print(I,Match[I],Visitor.Revision());}
            for(int Plate=-1;Plate<=7;++Plate) {
                for(int Mode=0;Mode<3;++Mode) {
                    FSpacePaint Paint{float(Size.first),float(Size.second),0,{}};
                    ArcadePrints::Draw(Paint,12,18,Paint.W,Paint.H,Visitor,Plate,Mode>0,Mode==2);
                    if(!Card::Valid(Plate) && !(Plate==6 && Count==6)) {
                        assert(Paint.Marks==0 && Paint.Words.empty());
                    } else {
                        assert(Paint.Marks>35 && Paint.Words.size()>=12);
                        if(Plate<Count || Plate==6) {assert(Paint.Marks>77);}
                    }
                }
            }
        }
    }
}
"""


class ArcadePictures(unittest.TestCase):
    def test_printed_pages_fit_and_lock(self):
        native(CANVAS+CHECK,paint=True)


if __name__=="__main__":
    unittest.main()
