#include "SpacePaint.h"

#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Font.h"
#include "Engine/Texture.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"

namespace
{
	FSlateFontInfo Type(const FSpacePaint::EStyle Style, const float PictureElements, const int32 Tracking = 0)
	{
		// The engine's own typefaces: Roboto for words, a fixed-width face for figures that change.
		// Cache lookup attempts once so missing cooked fonts (e.g. DroidSansMono) NEVER trigger
		// synchronous LoadObject / FlushAsyncLoading stalls every frame on HUD & cockpit MFDs!
		static TWeakObjectPtr<UFont> Roboto;
		static TWeakObjectPtr<UFont> Fixed;
		static bool bTriedRoboto = false;
		static bool bTriedFixed = false;
		if (!bTriedRoboto && !Roboto.IsValid())
		{
			bTriedRoboto = true;
			Roboto = LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/Roboto.Roboto"));
		}
		if (!bTriedFixed && !Fixed.IsValid())
		{
			bTriedFixed = true;
			Fixed = LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/DroidSansMono.DroidSansMono"));
		}
		static const FName Names[] = {FName(TEXT("Regular")), FName(TEXT("Bold")), FName(TEXT("Light")), NAME_None};
		// Type sizes are in points at 96 to the inch: three quarters of a point to the picture element.
		// Fall back cleanly to Roboto when DroidSansMono isn't cooked so Slate never spams null-UFont warnings.
		UFont* ChosenFont = (Style == FSpacePaint::Mono && Fixed.IsValid()) ? Fixed.Get() : Roboto.Get();
		const FName TypefaceName = (Style == FSpacePaint::Mono && Fixed.IsValid()) ? NAME_None : Names[Style == FSpacePaint::Mono ? 0 : Style];
		FSlateFontInfo Info(ChosenFont, FMath::Max(PictureElements * 0.75f, 4.f), TypefaceName);
		Info.LetterSpacing = Tracking;
		return Info;
	}
}

void FSpacePaint::Rect(const float X, const float Y, const float W, const float H, const FLinearColor& Colour) const
{
	FCanvasTileItem Item(Origin + FVector2D(X, Y) * Unit, FVector2D(W, H) * Unit, Colour);
	Item.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Item);
}

void FSpacePaint::Frame(const float X, const float Y, const float W, const float H, const FLinearColor& Colour, const float Thick) const
{
	Rect(X, Y, W, Thick, Colour);
	Rect(X, Y + H - Thick, W, Thick, Colour);
	Rect(X, Y + Thick, Thick, H - 2.f * Thick, Colour);
	Rect(X + W - Thick, Y + Thick, Thick, H - 2.f * Thick, Colour);
}

void FSpacePaint::Line(const float X0, const float Y0, const float X1, const float Y1, const FLinearColor& Colour, const float Thick) const
{
	FCanvasLineItem Item(Origin + FVector2D(X0, Y0) * Unit, Origin + FVector2D(X1, Y1) * Unit);
	Item.SetColor(Colour);
	Item.LineThickness = FMath::Max(Thick * Unit, 1.f);
	Item.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Item);
}

void FSpacePaint::Arc(const float X, const float Y, const float Radius, const FLinearColor& Colour, const float Thick, const float FromDeg, const float ToDeg,
	const float DashDeg) const
{
	const float Sweep = ToDeg - FromDeg;
	const int32 Steps = FMath::Clamp(FMath::CeilToInt(FMath::Abs(Sweep) / 360.f * FMath::Clamp(Radius * Unit * 0.9f, 24.f, 160.f)), 2, 160);
	FVector2D Last;
	for (int32 Step = 0; Step <= Steps; ++Step)
	{
		const float Degrees = FromDeg + Sweep * Step / Steps;
		const float A = FMath::DegreesToRadians(Degrees);
		const FVector2D Point(X + FMath::Sin(A) * Radius, Y - FMath::Cos(A) * Radius);
		const bool bGap = DashDeg > 0.f && FMath::Fmod(FMath::Abs(Degrees - FromDeg), DashDeg * 2.f) > DashDeg;
		if (Step > 0 && !bGap)
		{
			Line(Last, Point, Colour, Thick);
		}
		Last = Point;
	}
}

void FSpacePaint::Triangle(const FVector2D& A, const FVector2D& B, const FVector2D& C, const FLinearColor& Colour) const
{
	FCanvasTriangleItem Item(Origin + A * Unit, Origin + B * Unit, Origin + C * Unit, GWhiteTexture);
	Item.SetColor(Colour);
	Item.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Item);
}

void FSpacePaint::Disc(const float X, const float Y, const float Radius, const FLinearColor& Colour) const
{
	const int32 Steps = FMath::Clamp(FMath::CeilToInt(Radius * Unit * 0.7f), 10, 72);
	const FVector2D Middle(X, Y);
	FVector2D Last(X, Y - Radius);
	for (int32 Step = 1; Step <= Steps; ++Step)
	{
		const float A = UE_TWO_PI * Step / Steps;
		const FVector2D Point(X + FMath::Sin(A) * Radius, Y - FMath::Cos(A) * Radius);
		Triangle(Middle, Last, Point, Colour);
		Last = Point;
	}
}

void FSpacePaint::Triangle(const FVector2D& A, const FVector2D& B, const FVector2D& C, const FLinearColor& ColourA, const FLinearColor& ColourB, const FLinearColor& ColourC) const
{
	FCanvasUVTri Tri;
	Tri.V0_Pos = Origin + A * Unit;
	Tri.V1_Pos = Origin + B * Unit;
	Tri.V2_Pos = Origin + C * Unit;
	Tri.V0_Color = ColourA;
	Tri.V1_Color = ColourB;
	Tri.V2_Color = ColourC;
	FCanvasTriangleItem Item(Tri, GWhiteTexture);
	Item.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Item);
}

float FSpacePaint::Measure(const FString& Words, const float Size, const EStyle Style, const int32 Tracking) const
{
	if (!FSlateApplication::IsInitialized())
	{
		return Words.Len() * Size * 0.55f;
	}
	const TSharedRef<FSlateFontMeasure> Service = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
	return static_cast<float>(Service->Measure(Words, Type(Style, Size * Unit, Tracking)).X) / Unit;
}

float FSpacePaint::Text(const FString& Words, const float X, const float Y, const float Size, const FLinearColor& Colour, const EAlign Align, const EStyle Style, const int32 Tracking) const
{
	const float Width = Align == Left ? 0.f : Measure(Words, Size, Style, Tracking);
	const float Left0 = Align == Left ? X : Align == Centre ? X - Width * 0.5f : X - Width;
	FCanvasTextItem Item(Origin + FVector2D(Left0, Y) * Unit, FText::FromString(Words), Type(Style, Size * Unit, Tracking), Colour);
	Canvas->DrawItem(Item);
	return Width;
}

void FSpacePaint::Picture(UTexture* Texture, const float X, const float Y, const float W, const float H, const FLinearColor& Tint, const float U0, const float V0,
	const float U1, const float V1) const
{
	if (!Texture || !Texture->GetResource())
	{
		return;
	}
	FCanvasTileItem Item(Origin + FVector2D(X, Y) * Unit, Texture->GetResource(), FVector2D(W, H) * Unit, FVector2D(U0, V0), FVector2D(U1, V1), Tint);
	Item.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Item);
}

void FSpacePaint::Bar(const float X, const float Y, const float W, const float H, const double Fill, const FLinearColor& Colour) const
{
	Rect(X, Y, W, H, FLinearColor(Colour.R, Colour.G, Colour.B, 0.16f));
	Rect(X, Y, W * static_cast<float>(FMath::Clamp(Fill, 0.0, 1.0)), H, Colour);
}
