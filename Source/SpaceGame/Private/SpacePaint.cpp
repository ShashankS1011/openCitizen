#include "SpacePaint.h"

#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Font.h"
#include "Engine/Texture.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"

namespace
{
	/** Two weights the engine's Roboto asset leaves out, straight from the type files that ship with every build. */
	UFont* MoreWeights()
	{
		static UFont* Made = []() -> UFont*
		{
			const FString Folder = FPaths::EngineContentDir() / TEXT("Slate/Fonts");
			const FString Middle = Folder / TEXT("Roboto-Medium.ttf"), Thin = Folder / TEXT("Roboto-BoldCondensed.ttf");
			if (!FPaths::FileExists(Middle) || !FPaths::FileExists(Thin)) { return nullptr; }
			UFont* Font = NewObject<UFont>(GetTransientPackage(), TEXT("SpaceMoreWeights"));
			Font->AddToRoot();
			Font->FontCacheType = EFontCacheType::Runtime;
			TArray<FTypefaceEntry>& Faces = Font->GetMutableInternalCompositeFont().DefaultTypeface.Fonts;
			Faces.Emplace(FName(TEXT("Medium")), Middle, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
			Faces.Emplace(FName(TEXT("Narrow")), Thin, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
			return Font;
		}();
		return Made;
	}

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
		static const FName Names[] = {FName(TEXT("Regular")), FName(TEXT("Bold")), FName(TEXT("Light")), NAME_None, FName(TEXT("Medium")), FName(TEXT("Narrow"))};
		if (Style == FSpacePaint::Medium || Style == FSpacePaint::Narrow)
		{
			if (UFont* More = MoreWeights())
			{
				FSlateFontInfo Info(More, FMath::Max(PictureElements * 0.75f, 4.f), Names[Style]);
				Info.LetterSpacing = Tracking;
				return Info;
			}
			return Type(FSpacePaint::Bold, PictureElements, Tracking);
		}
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

namespace
{
	bool HardLines()
	{
		static const bool bHard = FParse::Param(FCommandLine::Get(), TEXT("PriorHudLines"));
		return bHard;
	}

	/**
	 * One stroke through these points, in picture elements. The canvas has no smoothing of its own, so a slanting line
	 * came out as a staircase: here the last element at each side fades out, and bends are joined rather than overlapped.
	 */
	void Stroke(UCanvas& Canvas, const TArray<FVector2D, TInlineAllocator<4>>& Points, const FLinearColor& Colour, const double Width)
	{
		const int32 Num = Points.Num();
		if (Num < 2) { return; }
		const double Outer = Width*.5+.5, Inner = FMath::Max(Width*.5-.5, 0.);
		FLinearColor Clear = Colour;
		Clear.A = 0.f;
		TArray<FVector2D, TInlineAllocator<8>> Across;
		Across.SetNum(Num);
		for (int32 I = 0; I < Num; ++I)
		{
			const FVector2D In = (Points[I]-Points[FMath::Max(I-1, 0)]).GetSafeNormal(), Out = (Points[FMath::Min(I+1, Num-1)]-Points[I]).GetSafeNormal();
			const FVector2D Way = (In+Out).GetSafeNormal();
			// (A sharp corner would throw its point far out: no more than twice the width.)
			const FVector2D Along = I == 0 ? Out : I == Num-1 ? In : Way;
			const double Lean = I == 0 || I == Num-1 ? 1. : FMath::Max(Along.Dot(Out), .5);
			Across[I] = FVector2D(-Along.Y, Along.X)/Lean;
		}
		TArray<FCanvasUVTri> Tris;
		Tris.Reserve((Num-1)*6);
		const auto Band = [&](const int32 I, const double From, const double To, const FLinearColor& First, const FLinearColor& Second)
		{
			FCanvasUVTri Tri;
			Tri.V0_Pos = Points[I]+Across[I]*From;
			Tri.V1_Pos = Points[I]+Across[I]*To;
			Tri.V2_Pos = Points[I+1]+Across[I+1]*From;
			Tri.V0_Color = Tri.V2_Color = First;
			Tri.V1_Color = Second;
			Tris.Add(Tri);
			Tri.V0_Pos = Tri.V2_Pos;
			Tri.V2_Pos = Points[I+1]+Across[I+1]*To;
			Tri.V2_Color = Second;
			Tris.Add(Tri);
		};
		for (int32 I = 0; I+1 < Num; ++I)
		{
			Band(I, -Outer, -Inner, Clear, Colour);
			if (Inner > 0.) { Band(I, -Inner, Inner, Colour, Colour); }
			Band(I, Inner, Outer, Colour, Clear);
		}
		FCanvasTriangleItem Item(Tris, GWhiteTexture);
		Item.BlendMode = SE_BLEND_Translucent;
		Canvas.DrawItem(Item);
	}
}

void FSpacePaint::Line(const float X0, const float Y0, const float X1, const float Y1, const FLinearColor& Colour, const float Thick) const
{
	const FVector2D A = Origin + FVector2D(X0, Y0) * Unit, B = Origin + FVector2D(X1, Y1) * Unit;
	if (!HardLines())
	{
		if (Canvas) { Stroke(*Canvas, {A, B}, Colour, FMath::Max(Thick * Unit, 1.2f)); }
		return;
	}
	FCanvasLineItem Item(A, B);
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
	TArray<FVector2D, TInlineAllocator<4>> Points;
	const auto Flush = [&]()
	{
		if (HardLines())
		{
			for (int32 I = 1; I < Points.Num(); ++I) { Line((Points[I-1]-Origin)/Unit, (Points[I]-Origin)/Unit, Colour, Thick); }
		}
		else if (Canvas) { Stroke(*Canvas, Points, Colour, FMath::Max(Thick * Unit, 1.2f)); }
		Points.Reset();
	};
	for (int32 Step = 0; Step <= Steps; ++Step)
	{
		const float Degrees = FromDeg + Sweep * Step / Steps;
		const float A = FMath::DegreesToRadians(Degrees);
		const FVector2D Point = Origin + FVector2D(X + FMath::Sin(A) * Radius, Y - FMath::Cos(A) * Radius) * Unit;
		if (Step > 0 && DashDeg > 0.f && FMath::Fmod(FMath::Abs(Degrees - FromDeg), DashDeg * 2.f) > DashDeg) { Flush(); }
		Points.Add(Point);
	}
	Flush();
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
	if (!HardLines() && Canvas)
	{
		FLinearColor Clear = Colour;
		Clear.A = 0.f;
		TArray<FCanvasUVTri> Rim;
		for (int32 Step = 0; Step < Steps; ++Step)
		{
			const auto At = [&](const int32 I, const float Out)
			{
				const float A = UE_TWO_PI * I / Steps;
				return Origin + FVector2D(X, Y) * Unit + FVector2D(FMath::Sin(A), -FMath::Cos(A)) * (Radius * Unit + Out);
			};
			FCanvasUVTri Tri;
			Tri.V0_Pos = At(Step, 0.f);
			Tri.V1_Pos = At(Step, 1.f);
			Tri.V2_Pos = At(Step+1, 0.f);
			Tri.V0_Color = Tri.V2_Color = Colour;
			Tri.V1_Color = Clear;
			Rim.Add(Tri);
			Tri.V0_Pos = Tri.V2_Pos;
			Tri.V2_Pos = At(Step+1, 1.f);
			Tri.V2_Color = Clear;
			Rim.Add(Tri);
		}
		FCanvasTriangleItem Item(Rim, GWhiteTexture);
		Item.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Item);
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
