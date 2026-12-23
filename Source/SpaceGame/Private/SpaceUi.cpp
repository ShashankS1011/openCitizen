#include "SpaceUi.h"
#include "SpaceHudArt.h"

namespace
{
	// The pictures, each on a grid of 24 by 24 (y downward). Shapes are parted by ';':
	//   x,y x,y ...        a line through points
	//   z x,y x,y ...      the same, closed
	//   o x,y r            a circle
	//   a x,y r from to    an arc, degrees clockwise from the top
	struct FGlyphSource
	{
		const TCHAR* Name;
		const TCHAR* Shapes;
	};
	const FGlyphSource Sources[] = {
		{TEXT("pistol"), TEXT("z 3,8 19,8 19,11 12,11 11,13 9,13 8,20 4,20 5,12 3,12; 11,13 11,16 9,16")},
		{TEXT("rifle"), TEXT("z 1,10 15,10 15,9 23,9 23,11 15,11 15,12 12,12 11,17 9,17 9,13 6,13 3,16 1,16")},
		{TEXT("tool"), TEXT("z 5,21 3,19 11,11 13,13; a 16,8 5 250 560; 13,11 16,8")},
		{TEXT("scan"), TEXT("o 12,12 2.5; a 12,12 6 30 150; a 12,12 6 210 330; a 12,12 10 40 140; a 12,12 10 220 320")},
		{TEXT("vest"), TEXT("z 6,3 9,3 12,6 15,3 18,3 20,8 18,10 18,21 6,21 6,10 4,8; 12,6 12,21")},
		{TEXT("med"), TEXT("z 9,4 15,4 15,9 20,9 20,15 15,15 15,20 9,20 9,15 4,15 4,9 9,9")},
		{TEXT("food"), TEXT("o 12,14 7; 12,7 14,3; 14,3 17,4")},
		{TEXT("part"), TEXT("o 12,12 3; z 10,3 14,3 15,6 18,5 20,8 18,10 21,12 18,14 20,17 18,19 15,18 14,21 10,21 9,18 6,19 4,17 6,14 3,12 6,10 4,8 6,5 9,6")},
		{TEXT("splice"), TEXT("2,12 8,12; 16,12 22,12; z 8,9 16,9 16,15 8,15; 10,9 10,15; 14,9 14,15")},
		{TEXT("plate"), TEXT("z 4,6 20,6 20,18 4,18; o 7,9 0.9; o 17,9 0.9; o 7,15 0.9; o 17,15 0.9; 9,14 15,10")},
		{TEXT("core"), TEXT("z 12,3 20,7.5 20,16.5 12,21 4,16.5 4,7.5; o 12,12 3.2; 12,3 12,8.8; 12,15.2 12,21")},
		{TEXT("badge"), TEXT("z 12,3 19,6 19,13 12,21 5,13 5,6; 9,11 11.5,14 16,9")},
		{TEXT("chip"), TEXT("z 7,7 17,7 17,17 7,17; 9,4 9,7; 12,4 12,7; 15,4 15,7; 9,17 9,20; 12,17 12,20; 15,17 15,20; 4,9 7,9; 4,12 7,12; 4,15 7,15; 17,9 20,9; 17,12 20,12; 17,15 20,15")},
		{TEXT("gem"), TEXT("z 8,4 16,4 21,10 12,21 3,10; 3,10 21,10; 8,4 12,10 16,4; 12,10 12,21")},
		{TEXT("ore"), TEXT("z 5,9 10,4 17,6 20,12 17,19 9,20 4,15; 10,4 12,11 20,12; 12,11 9,20")},
		{TEXT("ice"), TEXT("z 12,2 21,7 21,17 12,22 3,17 3,7; 12,2 12,22; 3,7 21,17; 21,7 3,17")},
		{TEXT("ingot"), TEXT("z 6,10 18,10 21,18 3,18; z 6,10 8,6 16,6 18,10")},
		{TEXT("box"), TEXT("z 4,8 12,4 20,8 20,17 12,21 4,17; 4,8 12,12 20,8; 12,12 12,21")},
		{TEXT("reactor"), TEXT("o 12,12 8.5; o 12,12 3; 12,3.5 12,9; 12,15 12,20.5; 3.5,12 9,12; 15,12 20.5,12")},
		{TEXT("shield"), TEXT("z 12,3 20,6 20,12 12,21 4,12 4,6; z 12,7 16.5,8.8 16.5,12 12,16.5 7.5,12 7.5,8.8")},
		{TEXT("engine"), TEXT("z 3,7 12,7 15,9 15,15 12,17 3,17; z 15,10 21,7 21,17 15,14; 6,7 6,17; 9,7 9,17")},
		{TEXT("drive"), TEXT("o 12,12 9; a 12,12 6 0 270; a 12,12 3 90 360; o 12,12 0.8")},
		{TEXT("cooler"), TEXT("12,3 12,21; 4.2,7.5 19.8,16.5; 19.8,7.5 4.2,16.5; 10,4.5 12,6.5 14,4.5; 10,19.5 12,17.5 14,19.5")},
		{TEXT("air"), TEXT("3,8 8,6 13,8 18,6 21,7; 3,12 8,10 13,12 18,10 21,11; 3,16 8,14 13,16 18,14 21,15")},
		{TEXT("cap"), TEXT("z 7,6 17,6 17,21 7,21; z 10,3 14,3 14,6 10,6; 13,9 10,14 14,14 11,19")},
		{TEXT("tank"), TEXT("z 7,4 17,4 19,7 19,17 17,20 7,20 5,17 5,7; 5,10 19,10; 5,14 19,14")},
		{TEXT("gun"), TEXT("z 2,9 14,9 14,15 2,15; z 14,10.5 22,10.5 22,13.5 14,13.5; 5,15 5,19 9,19 9,15")},
		{TEXT("laser"), TEXT("z 2,9 12,9 12,15 2,15; 12,12 15,12; 17,12 22,12; 16.5,7.5 18.5,9.5; 16.5,16.5 18.5,14.5")},
		{TEXT("turret"), TEXT("a 12,17 7 -90 90; z 3,17 21,17 21,20 3,20; 11,10 17,3; 13.5,10.6 19.5,4.5")},
		{TEXT("rack"), TEXT("z 4,4 20,4 20,20 4,20; 4,9.3 20,9.3; 4,14.6 20,14.6; 12,4 12,20")},
		{TEXT("star"), TEXT("z 12,2 14.5,9 22,9 16,13.5 18.5,21 12,16.5 5.5,21 8,13.5 2,9 9.5,9")},
		{TEXT("hex"), TEXT("z 12,2 21,7 21,17 12,22 3,17 3,7; z 12,7 16.5,9.5 16.5,14.5 12,17 7.5,14.5 7.5,9.5")},
		{TEXT("leaf"), TEXT("z 12,3 19,9 17,17 12,21 7,17 5,9; 12,7 12,21; 12,12 16,9; 12,15 8,12")},
		{TEXT("ring"), TEXT("o 12,12 5; 2,16.5 8,14; 16,10 22,7.5; 3,18 21,10.5")},
		{TEXT("kite"), TEXT("z 12,2 20,10 12,22 4,10; 4,10 20,10; 12,2 12,22")},
		{TEXT("dot"), TEXT("o 12,12 4")},
		{TEXT("person"), TEXT("o 12,7 4; z 4,21 5,15.5 9,12.5 15,12.5 19,15.5 20,21")},
		{TEXT("ship"), TEXT("z 12,2 15,9 21,14 21,17 14,15 13,21 11,21 10,15 3,17 3,14 9,9")},
		{TEXT("credits"), TEXT("o 12,12 9; a 12,12 4.5 120 420")},
		{TEXT("warning"), TEXT("z 12,3 22,20 2,20; 12,9 12,15; o 12,17.5 0.5")},
		{TEXT("check"), TEXT("4,13 9,18 20,6")},
		{TEXT("lock"), TEXT("z 6,11 18,11 18,20 6,20; a 12,11 4 -90 90")},
		{TEXT("jobs"), TEXT("z 6,5 18,5 18,21 6,21; z 9,3 15,3 15,7 9,7; 9,11 15,11; 9,14 15,14; 9,17 13,17")},
		{TEXT("nav"), TEXT("o 12,12 9; z 12,5 14,12 12,19 10,12")},
		{TEXT("market"), TEXT("12,4 12,20; 4,8 20,8; a 6.5,13 3.5 90 270; a 17.5,13 3.5 90 270; 4,8 3,13; 4,8 10,13; 20,8 14,13; 20,8 21,13; 8,20 16,20")},
		{TEXT("yard"), TEXT("z 3,19 3,11 12,5 21,11 21,19; 8,19 8,13 16,13 16,19; 12,5 12,2")},
		{TEXT("line"), TEXT("2,12 7,12 9,8 12,16 15,8 17,12 22,12")},
		{TEXT("elevator"), TEXT("z 5,3 19,3 19,21 5,21; 8,10 12,6 16,10; 8,14 12,18 16,14")},
	};

	struct FShape
	{
		enum EType { Line, Closed, Circle, Arc } Type = Line;
		TArray<FVector2D> Points; // for circles and arcs: the middle; then (radius, 0); for arcs then (from, to)
	};

	const TMap<FString, TArray<FShape>>& Glyphs()
	{
		static TMap<FString, TArray<FShape>> All;
		if (All.Num() > 0)
		{
			return All;
		}
		for (const FGlyphSource& Source : Sources)
		{
			TArray<FShape> Shapes;
			TArray<FString> Parts;
			FString(Source.Shapes).ParseIntoArray(Parts, TEXT(";"));
			for (const FString& Part : Parts)
			{
				TArray<FString> Words;
				Part.TrimStartAndEnd().ParseIntoArrayWS(Words);
				if (Words.IsEmpty())
				{
					continue;
				}
				FShape Shape;
				int32 First = 0;
				if (Words[0] == TEXT("z"))
				{
					Shape.Type = FShape::Closed;
					First = 1;
				}
				else if (Words[0] == TEXT("o"))
				{
					Shape.Type = FShape::Circle;
					First = 1;
				}
				else if (Words[0] == TEXT("a"))
				{
					Shape.Type = FShape::Arc;
					First = 1;
				}
				for (int32 Index = First; Index < Words.Num(); ++Index)
				{
					FString Left;
					FString Right;
					if (Words[Index].Split(TEXT(","), &Left, &Right))
					{
						Shape.Points.Add(FVector2D(FCString::Atof(*Left), FCString::Atof(*Right)));
					}
					else
					{
						Shape.Points.Add(FVector2D(FCString::Atof(*Words[Index]), 0.0));
					}
				}
				Shapes.Add(MoveTemp(Shape));
			}
			All.Add(Source.Name, MoveTemp(Shapes));
		}
		return All;
	}
}

FLinearColor SpaceUi::Fade(const FLinearColor& Colour, const float Alpha)
{
	return FLinearColor(Colour.R, Colour.G, Colour.B, Colour.A * Alpha);
}

FLinearColor SpaceUi::Health(const double Share)
{
	const float T = static_cast<float>(FMath::Clamp(Share, 0.0, 1.0));
	return T < 0.5f ? FMath::Lerp(Red, Amber, T * 2.f) : FMath::Lerp(Amber, Green, (T - 0.5f) * 2.f);
}

void SpaceUi::Gradient(const FSpacePaint& Paint, const float X, const float Y, const float W, const float H, const FLinearColor& First, const FLinearColor& Second, const bool bAcross)
{
	const FVector2D A(X, Y);
	const FVector2D B(X + W, Y);
	const FVector2D C(X + W, Y + H);
	const FVector2D D(X, Y + H);
	if (bAcross)
	{
		Paint.Triangle(A, B, C, First, Second, Second);
		Paint.Triangle(A, C, D, First, Second, First);
	}
	else
	{
		Paint.Triangle(A, B, C, First, First, Second);
		Paint.Triangle(A, C, D, First, Second, Second);
	}
}

void SpaceUi::Panel(const FSpacePaint& Paint, const float X, const float Y, const float W, const float H, const float Cut, const FLinearColor& Edge, const float Alpha)
{
	// The pane: darker toward the foot. Its top left and bottom right corners are cut away.
	const FLinearColor Top = Fade(Deep, Alpha);
	const FLinearColor Foot = Fade(Deeper, Alpha);
	const auto At = [&](const float PX, const float PY) { return FMath::Lerp(Top, Foot, FMath::Clamp((PY - Y) / FMath::Max(H, 1.f), 0.f, 1.f)); };
	const FVector2D Corners[] = {FVector2D(X + Cut, Y), FVector2D(X + W, Y), FVector2D(X + W, Y + H - Cut), FVector2D(X + W - Cut, Y + H), FVector2D(X, Y + H), FVector2D(X, Y + Cut)};
	const FVector2D Middle(X + W * 0.5f, Y + H * 0.5f);
	for (int32 Index = 0; Index < 6; ++Index)
	{
		const FVector2D& P = Corners[Index];
		const FVector2D& Q = Corners[(Index + 1) % 6];
		Paint.Triangle(Middle, P, Q, At(Middle.X, Middle.Y), At(P.X, P.Y), At(Q.X, Q.Y));
	}
	// A faint sheen across the top.
	Gradient(Paint, X + Cut, Y + 1.f, W - Cut - 1.f, FMath::Min(H * 0.25f, 90.f), Fade(Edge, 0.10f * Alpha), Fade(Edge, 0.f));
	const FLinearColor Line = Fade(Edge, 0.55f * Alpha);
	for (int32 Index = 0; Index < 6; ++Index)
	{
		Paint.Line(Corners[Index], Corners[(Index + 1) % 6], Line, 1.2f);
	}
	// Bright ticks where the corners are cut, and brackets at the square ones.
	const FLinearColor Bright = Fade(Edge, FMath::Min(1.8f * Alpha, 1.f) * 1.f);
	Paint.Line(Corners[5], Corners[0], Fade(Bright, 1.6f), 2.4f);
	Paint.Line(Corners[2], Corners[3], Fade(Bright, 1.6f), 2.4f);
	const float Tick = FMath::Min(26.f, FMath::Min(W, H) * 0.2f);
	Paint.Line(X + W - Tick, Y, X + W, Y, Bright, 2.4f);
	Paint.Line(X + W, Y, X + W, Y + Tick, Bright, 2.4f);
	Paint.Line(X, Y + H - Tick, X, Y + H, Bright, 2.4f);
	Paint.Line(X, Y + H, X + Tick, Y + H, Bright, 2.4f);
}

namespace
{
	int32 MenuLooks = 0;
}

SpaceUi::FMenuLook::FMenuLook() { ++MenuLooks; }
SpaceUi::FMenuLook::~FMenuLook() { --MenuLooks; }

FString SpaceUi::Proper(const FString& Name)
{
	for (const TCHAR Letter : Name) { if (FChar::IsLower(Letter)) { return Name; } }
	if (Name.Len() <= 3) { return Name; }
	FString Out = Name;
	bool bInside = false;
	for (TCHAR& Letter : Out)
	{
		if (bInside) { Letter = FChar::ToLower(Letter); }
		bInside = FChar::IsAlpha(Letter) || FChar::IsDigit(Letter) || Letter == TCHAR('\'') || Letter == TCHAR(0x2019);
	}
	return Out;
}

FString SpaceUi::Sentence(const FString& Words)
{
	FString Out = Words;
	bool bSmall = false;
	for (const TCHAR Letter : Words) { bSmall = bSmall || FChar::IsLower(Letter); }
	if (!bSmall && Words.Len() > 4) { Out = Words.ToLower(); }
	for (TCHAR& Letter : Out)
	{
		if (FChar::IsAlpha(Letter)) { Letter = FChar::ToUpper(Letter); break; }
		if (FChar::IsDigit(Letter)) { break; }
	}
	return Out;
}

void SpaceUi::Card(const FSpacePaint& Paint, const float X, const float Y, const float W, const float H, const FLinearColor& Edge, const float Alpha)
{
	if (MenuLooks > 0) { SpaceHudArt::Round(Paint, X, Y, W, H, 14.f, FLinearColor(.80f, .90f, 1.f, .055f*Alpha)); return; }
	Gradient(Paint, X, Y, W, H, Fade(Edge, 0.085f * Alpha), Fade(Edge, 0.025f * Alpha));
	Paint.Frame(X, Y, W, H, Fade(Edge, 0.28f * Alpha), 1.f);
	Paint.Rect(X, Y, 3.f, H, Fade(Edge, 0.8f * Alpha));
}

float SpaceUi::Key(const FSpacePaint& Paint, const FString& Legend, const FString& Words, const float X, const float Y, const float Alpha)
{
	if (MenuLooks > 0)
	{
		const float Cap = SpaceHudArt::Cap(Paint, Legend, X, Y+14.f, 25.f, .92f*Alpha);
		if (Words.IsEmpty()) { return Cap; }
		const FString Said = Sentence(Words);
		SpaceHudArt::Words(Paint, Said, X+Cap+9.f, Y+3.f, 18.f, Fade(Ink, .82f*Alpha));
		return Cap+9.f+Paint.Measure(Said, 18.f, FSpacePaint::Medium);
	}
	const float LegendWide = Paint.Measure(Legend, 17.f, FSpacePaint::Bold);
	const float CapWide = FMath::Max(LegendWide + 16.f, 30.f);
	const float WordsWide = Paint.Measure(Words, 19.f);
	// A dark plate under the whole hint: over a bright sky or grass the words were gone.
	Paint.Rect(X - 4.f, Y - 4.f, CapWide + WordsWide + (WordsWide > 0.f ? 22.f : 8.f), 36.f, FLinearColor(.004f, .014f, .02f, .5f * FMath::Min(1.f, Alpha * 1.25f)));
	Paint.Rect(X, Y, CapWide, 28.f, Fade(Glass, 0.12f * Alpha));
	Paint.Frame(X, Y, CapWide, 28.f, Fade(Glass, 0.55f * Alpha), 1.2f);
	Paint.Rect(X, Y + 25.f, CapWide, 3.f, Fade(Glass, 0.4f * Alpha));
	Paint.Text(Legend, X + CapWide * 0.5f, Y + 3.5f, 17.f, Fade(Ink, Alpha), FSpacePaint::Centre, FSpacePaint::Bold);
	Paint.Text(Words, X + CapWide + 9.f, Y + 2.5f, 19.f, Fade(Ink, .86f * Alpha));
	return CapWide + 9.f + WordsWide;
}

void SpaceUi::Meter(const FSpacePaint& Paint, const float X, const float Y, const float W, const float H, const double Share, const FLinearColor& Colour, const int32 Segments)
{
	const float Fill = static_cast<float>(FMath::Clamp(Share, 0.0, 1.0));
	if (MenuLooks > 0)
	{
		SpaceHudArt::Round(Paint, X, Y, W, H, H*.5f, FLinearColor(.9f, .95f, 1.f, .13f*Colour.A));
		if (Fill > .004f) { SpaceHudArt::Round(Paint, X, Y, FMath::Max(W*Fill, H), H, H*.5f, Colour); }
		return;
	}
	if (Segments <= 1)
	{
		Paint.Rect(X, Y, W, H, Fade(Colour, 0.16f));
		Paint.Rect(X, Y, W * Fill, H, Colour);
		return;
	}
	const float Gap = 2.f;
	const float Each = (W - Gap * (Segments - 1)) / Segments;
	for (int32 Index = 0; Index < Segments; ++Index)
	{
		const float Lit = FMath::Clamp(Fill * Segments - Index, 0.f, 1.f);
		Paint.Rect(X + Index * (Each + Gap), Y, Each, H, Fade(Colour, 0.16f));
		if (Lit > 0.f)
		{
			Paint.Rect(X + Index * (Each + Gap), Y, Each * Lit, H, Colour);
		}
	}
}

float SpaceUi::Wrapped(const FSpacePaint& Paint, const FString& Words, const float X, const float Y, const float W, const float Size, const FLinearColor& Colour, const float LineGap,
	const FSpacePaint::EStyle Style, const int32 MaxLines)
{
	TArray<FString> Each;
	Words.ParseIntoArrayWS(Each);
	FString Line;
	float Down = 0.f;
	int32 Lines = 0;
	for (int32 Index = 0; Index < Each.Num(); ++Index)
	{
		const FString Longer = Line.IsEmpty() ? Each[Index] : Line + TEXT(" ") + Each[Index];
		if (!Line.IsEmpty() && Paint.Measure(Longer, Size, Style) > W)
		{
			if (++Lines >= MaxLines)
			{
				Line += TEXT("…");
				break;
			}
			Paint.Text(Line, X, Y + Down, Size, Colour, FSpacePaint::Left, Style);
			Down += Size * LineGap;
			Line = Each[Index];
		}
		else
		{
			Line = Longer;
		}
	}
	if (!Line.IsEmpty())
	{
		Paint.Text(Line, X, Y + Down, Size, Colour, FSpacePaint::Left, Style);
		Down += Size * LineGap;
	}
	return Down;
}

float SpaceUi::Label(const FSpacePaint& Paint, const FString& Words, const float X, const float Y, const float Size, const FLinearColor& Colour, const FSpacePaint::EAlign Align)
{
	if (MenuLooks > 0) { return Paint.Text(Sentence(Words), X, Y-1.f, Size*1.12f, Colour, Align, FSpacePaint::Medium); }
	return Paint.Text(Words.ToUpper(), X, Y, Size, Colour, Align, FSpacePaint::Bold, 140);
}

void SpaceUi::Glyph(const FSpacePaint& Paint, const FString& Name, const float X, const float Y, const float Size, const FLinearColor& Colour, const float Thick)
{
	const TArray<FShape>* Shapes = Glyphs().Find(Name);
	if (!Shapes)
	{
		Shapes = Glyphs().Find(TEXT("box"));
	}
	const float Scale = Size / 24.f;
	const float Pen = Thick > 0.f ? Thick : FMath::Max(Size / 17.f, 1.3f);
	const auto At = [X, Y, Scale](const FVector2D& Point) { return FVector2D(X + Point.X * Scale, Y + Point.Y * Scale); };
	for (const FShape& Shape : *Shapes)
	{
		if (Shape.Type == FShape::Circle && Shape.Points.Num() >= 2)
		{
			const FVector2D Middle = At(Shape.Points[0]);
			Paint.Arc(Middle.X, Middle.Y, Shape.Points[1].X * Scale, Colour, Pen);
		}
		else if (Shape.Type == FShape::Arc && Shape.Points.Num() >= 4)
		{
			const FVector2D Middle = At(Shape.Points[0]);
			Paint.Arc(Middle.X, Middle.Y, Shape.Points[1].X * Scale, Colour, Pen, Shape.Points[2].X, Shape.Points[3].X);
		}
		else if (Shape.Type == FShape::Line || Shape.Type == FShape::Closed)
		{
			for (int32 Index = 0; Index + 1 < Shape.Points.Num(); ++Index)
			{
				Paint.Line(At(Shape.Points[Index]), At(Shape.Points[Index + 1]), Colour, Pen);
			}
			if (Shape.Type == FShape::Closed && Shape.Points.Num() > 2)
			{
				Paint.Line(At(Shape.Points.Last()), At(Shape.Points[0]), Colour, Pen);
			}
		}
	}
}

TArray<FString> SpaceUi::GlyphNames()
{
	TArray<FString> Out;
	for (const FGlyphSource& Source : Sources)
	{
		Out.Add(Source.Name);
	}
	return Out;
}
