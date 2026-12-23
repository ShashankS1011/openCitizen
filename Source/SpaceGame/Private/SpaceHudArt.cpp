#include "SpaceHudArt.h"

#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Texture2D.h"
#include "Misc/Base64.h"
#include "Misc/Compression.h"
#include "SpaceHudGuns.inl"
#include "SpaceUi.h"

namespace
{
	/** A white picture whose alpha is this coverage. Kept for the life of the game: there are a handful. */
	UTexture2D* Mask(const TArray<uint8>& Cover, const int32 W, const int32 H)
	{
		UTexture2D* Made = UTexture2D::CreateTransient(W, H, PF_B8G8R8A8);
		if (!Made) { return nullptr; }
		Made->AddToRoot();
		Made->SRGB = false;
		Made->Filter = TF_Bilinear;
		Made->AddressX = Made->AddressY = TA_Clamp;
		Made->NeverStream = true;
		FTexture2DMipMap& Level = Made->GetPlatformData()->Mips[0];
		FColor* To = static_cast<FColor*>(Level.BulkData.Lock(LOCK_READ_WRITE));
		for (int32 I = 0; I < W*H; ++I) { To[I] = FColor(255, 255, 255, Cover[I]); }
		Level.BulkData.Unlock();
		Made->UpdateResource();
		return Made;
	}

	struct FCoverage
	{
		TArray<uint8> Of;
		int32 W = 0, H = 0;
	};

	const FCoverage& GunCoverage(const bool bRifle)
	{
		static FCoverage Made[2];
		static bool bRead[2] = {false, false};
		const int32 I = bRifle ? 0 : 1;
		if (!bRead[I])
		{
			bRead[I] = true;
			FCoverage& Out = Made[I];
			Out.W = bRifle ? RifleIconW : PistolIconW;
			Out.H = bRifle ? RifleIconH : PistolIconH;
			TArray<uint8> Packed;
			FBase64::Decode(FString(ANSI_TO_TCHAR(bRifle ? RifleIcon : PistolIcon)), Packed);
			Out.Of.SetNumZeroed(Out.W*Out.H);
			if (!FCompression::UncompressMemory(NAME_Zlib, Out.Of.GetData(), Out.Of.Num(), Packed.GetData(), Packed.Num())) { Out.W = Out.H = 0; Out.Of.Reset(); }
		}
		return Made[I];
	}

	/** The gun's picture made for exactly this many picture elements across, so that it is sharp and does not shimmer. */
	UTexture2D* GunPicture(const bool bRifle, const int32 Across)
	{
		static TMap<int32, UTexture2D*> Made;
		const int32 Key = Across*2+(bRifle ? 1 : 0);
		if (UTexture2D** Found = Made.Find(Key)) { return *Found; }
		if (Made.Num() > 40) { return Made.CreateIterator()->Value; } // (a size that slides would make one a frame)
		const FCoverage& From = GunCoverage(bRifle);
		if (From.W <= 0) { return nullptr; }
		const int32 W = FMath::Max(Across, 8), H = FMath::Max(FMath::RoundToInt(static_cast<float>(From.H)*W/From.W), 4);
		TArray<uint8> Cover;
		Cover.SetNumUninitialized(W*H);
		const double SX = static_cast<double>(From.W)/W, SY = static_cast<double>(From.H)/H;
		for (int32 Y = 0; Y < H; ++Y)
		{
			for (int32 X = 0; X < W; ++X)
			{
				// Mean over the element's own patch of the source.
				double Sum = 0., Area = 0.;
				const double X0 = X*SX, X1 = X0+FMath::Max(SX, 1.), Y0 = Y*SY, Y1 = Y0+FMath::Max(SY, 1.);
				for (int32 V = FMath::FloorToInt(Y0); V < FMath::Min(FMath::CeilToInt(Y1), From.H); ++V)
				{
					for (int32 U = FMath::FloorToInt(X0); U < FMath::Min(FMath::CeilToInt(X1), From.W); ++U)
					{
						const double Part = (FMath::Min(X1, U+1.)-FMath::Max(X0, static_cast<double>(U)))*(FMath::Min(Y1, V+1.)-FMath::Max(Y0, static_cast<double>(V)));
						Sum += Part*From.Of[V*From.W+U];
						Area += Part;
					}
				}
				Cover[Y*W+X] = static_cast<uint8>(FMath::Clamp(Area > 0. ? Sum/Area : 0., 0., 255.));
			}
		}
		return Made.Add(Key, Mask(Cover, W, H));
	}

	/** A round patch of shade that is flat in the middle and has no visible edge. */
	UTexture2D* ShadePicture()
	{
		static UTexture2D* Made = []()
		{
			constexpr int32 N = 64;
			TArray<uint8> Cover;
			Cover.SetNumUninitialized(N*N);
			for (int32 Y = 0; Y < N; ++Y)
			{
				for (int32 X = 0; X < N; ++X)
				{
					const double DX = (X+.5)/N*2.-1., DY = (Y+.5)/N*2.-1.;
					const double R = FMath::Min(FMath::Sqrt(DX*DX+DY*DY), 1.);
					const double S = 1.-R;
					Cover[Y*N+X] = static_cast<uint8>(FMath::RoundToInt(255.*S*S*S*(S*(S*6.-15.)+10.)));
				}
			}
			return Mask(Cover, N, N);
		}();
		return Made;
	}
}

float SpaceHudArt::Words(const FSpacePaint& Paint, const FString& Text, const float X, const float Y, const float Size, const FLinearColor& Colour, const FSpacePaint::EAlign Align,
	const FSpacePaint::EStyle Style, const int32 Tracking)
{
	if (Text.IsEmpty() || Colour.A <= .004f) { return 0.f; }
	const float Width = Paint.Measure(Text, Size, Style, Tracking);
	const float Left = Align == FSpacePaint::Left ? X : Align == FSpacePaint::Centre ? X-Width*.5f : X-Width;
	// Dark copies close round the letters: what keeps thin white type legible on grass and on concrete.
	const FLinearColor Dark(0.f, .004f, .008f, Colour.A);
	const float Near = 1.f/FMath::Max(Paint.Unit, .5f);
	Paint.Text(Text, Left, Y+1.5f*Near, Size, SpaceUi::Fade(Dark, .34f), FSpacePaint::Left, Style, Tracking);
	Paint.Text(Text, Left-Near, Y, Size, SpaceUi::Fade(Dark, .20f), FSpacePaint::Left, Style, Tracking);
	Paint.Text(Text, Left+Near, Y, Size, SpaceUi::Fade(Dark, .20f), FSpacePaint::Left, Style, Tracking);
	Paint.Text(Text, Left, Y, Size, Colour, FSpacePaint::Left, Style, Tracking);
	return Width;
}

void SpaceHudArt::Shade(const FSpacePaint& Paint, const float X, const float Y, const float W, const float H, const float Alpha, const float Feather)
{
	UTexture2D* Patch = ShadePicture();
	if (!Patch || Alpha <= .004f) { return; }
	const FLinearColor Dark(0.f, .005f, .010f, Alpha);
	// Nine parts of one round patch: its corners keep their size, its middle is drawn out to the words.
	const float FX = Feather, FY = FMath::Min(Feather, H*.5f+Feather*.62f);
	const float XS[4] = {X-FX, X+FX*.35f, FMath::Max(X+W-FX*.35f, X+FX*.35f), X+W+FX}, YS[4] = {Y-FY*.7f, Y+H*.5f-.5f, Y+H*.5f+.5f, Y+H+FY*.7f};
	const float US[4] = {0.f, .5f, .5f, 1.f};
	for (int32 J = 0; J < 3; ++J)
	{
		for (int32 I = 0; I < 3; ++I)
		{
			if (XS[I+1]-XS[I] <= .01f || YS[J+1]-YS[J] <= .01f) { continue; }
			Paint.Picture(Patch, XS[I], YS[J], XS[I+1]-XS[I], YS[J+1]-YS[J], Dark, US[I], US[J], US[I+1], US[J+1]);
		}
	}
}

void SpaceHudArt::Solid(const FSpacePaint& Paint, const TConstArrayView<FVector2D> Corners, const FLinearColor& Colour)
{
	const int32 Num = Corners.Num();
	if (Num < 3 || !Paint.Canvas || Colour.A <= .004f) { return; }
	double Area = 0.;
	for (int32 I = 0; I < Num; ++I) { Area += FVector2D::CrossProduct(Corners[I], Corners[(I+1)%Num]); }
	const double Side = Area > 0. ? 1. : -1.;
	TArray<FVector2D, TInlineAllocator<40>> In, Out;
	for (int32 I = 0; I < Num; ++I)
	{
		const FVector2D A = (Corners[I]-Corners[(I+Num-1)%Num]).GetSafeNormal(), B = (Corners[(I+1)%Num]-Corners[I]).GetSafeNormal();
		const FVector2D NA(A.Y*Side, -A.X*Side), NB(B.Y*Side, -B.X*Side);
		const FVector2D N = (NA+NB).GetSafeNormal();
		const FVector2D At = Paint.Origin+Corners[I]*Paint.Unit, Push = N*(.5/FMath::Max(N|NA, .35));
		In.Add(At-Push);
		Out.Add(At+Push);
	}
	FLinearColor Clear = Colour;
	Clear.A = 0.f;
	TArray<FCanvasUVTri> Tris;
	Tris.Reserve(Num*3);
	const auto Add = [&Tris](const FVector2D& A, const FVector2D& B, const FVector2D& C, const FLinearColor& CA, const FLinearColor& CB, const FLinearColor& CC)
	{
		FCanvasUVTri& Tri = Tris.AddDefaulted_GetRef();
		Tri.V0_Pos = A; Tri.V1_Pos = B; Tri.V2_Pos = C;
		Tri.V0_Color = CA; Tri.V1_Color = CB; Tri.V2_Color = CC;
	};
	for (int32 I = 0; I < Num; ++I)
	{
		const int32 J = (I+1)%Num;
		if (I > 0 && I < Num-1) { Add(In[0], In[I], In[J], Colour, Colour, Colour); }
		Add(In[I], Out[I], In[J], Colour, Clear, Colour);
		Add(In[J], Out[I], Out[J], Colour, Clear, Clear);
	}
	FCanvasTriangleItem Item(Tris, GWhiteTexture);
	Item.BlendMode = SE_BLEND_Translucent;
	Paint.Canvas->DrawItem(Item);
}

void SpaceHudArt::Round(const FSpacePaint& Paint, const float X, const float Y, const float W, const float H, const float Radius, const FLinearColor& Colour)
{
	const float R = FMath::Min(Radius, FMath::Min(W, H)*.5f);
	TArray<FVector2D, TInlineAllocator<40>> Points;
	const FVector2D Middles[4] = {{X+W-R, Y+R}, {X+W-R, Y+H-R}, {X+R, Y+H-R}, {X+R, Y+R}};
	const int32 Steps = FMath::Clamp(FMath::CeilToInt(R*Paint.Unit*.6f), 2, 8);
	for (int32 Corner = 0; Corner < 4; ++Corner)
	{
		for (int32 Step = 0; Step <= Steps; ++Step)
		{
			const double A = UE_HALF_PI*(Corner-1+static_cast<double>(Step)/Steps);
			Points.Add(Middles[Corner]+FVector2D(FMath::Cos(A), FMath::Sin(A))*R);
		}
	}
	Solid(Paint, Points, Colour);
}

float SpaceHudArt::Cap(const FSpacePaint& Paint, const FString& Letter, const float X, const float Y, const float Size, const float Alpha)
{
	const float Type = Size*(Letter.Len() > 1 ? .58f : .70f);
	const float Wide = FMath::Max(Size, Paint.Measure(Letter, Type, FSpacePaint::Bold)+Size*.56f);
	Shade(Paint, X, Y-Size*.5f, Wide, Size, .34f*Alpha, Size*.7f);
	Round(Paint, X, Y-Size*.5f, Wide, Size, Size*.21f, FLinearColor(.93f, .95f, .97f, .96f*Alpha));
	Paint.Text(Letter, X+Wide*.5f, Y-Type*.595f, Type, FLinearColor(.012f, .017f, .022f, Alpha), FSpacePaint::Centre, FSpacePaint::Bold);
	return Wide;
}

float SpaceHudArt::GunHeight(const bool bRifle, const float W) { return bRifle ? W*RifleIconH/RifleIconW : W*PistolIconH/PistolIconW; }

void SpaceHudArt::Gun(const FSpacePaint& Paint, const bool bRifle, const float X, const float Y, const float W, const FLinearColor& Colour)
{
	UTexture2D* Picture = GunPicture(bRifle, FMath::RoundToInt(W*Paint.Unit));
	if (!Picture || Colour.A <= .004f) { return; }
	const float U = Paint.Unit;
	// On whole picture elements, or the outline softens.
	const float Left = FMath::RoundToFloat(X*U)/U, Top = FMath::RoundToFloat((Y-GunHeight(bRifle, W)*.5f)*U)/U;
	const float Wide = Picture->GetSizeX()/U, High = Picture->GetSizeY()/U;
	const FLinearColor Dark(0.f, .004f, .008f, .30f*Colour.A);
	Paint.Picture(Picture, Left+1.f/U, Top+1.f/U, Wide, High, Dark);
	Paint.Picture(Picture, Left-1.f/U, Top+1.f/U, Wide, High, Dark);
	Paint.Picture(Picture, Left, Top, Wide, High, Colour);
}

TArray<FString> SpaceHudArt::Broken(const FSpacePaint& Paint, const FString& Text, const float Size, const float W, const FSpacePaint::EStyle Style, const int32 Most)
{
	TArray<FString> Parts, Lines;
	Text.ParseIntoArray(Parts, TEXT(" "));
	const float Whole = Paint.Measure(Text, Size, Style);
	const int32 Wanted = FMath::Clamp(FMath::CeilToInt(Whole/W), 1, Most);
	// Lines of about the same length: a last line of one word looks like a mistake.
	const float Goal = Wanted == 1 ? Whole+10.f : FMath::Min(W, Whole/Wanted*1.06f+Size);
	FString Line;
	for (const FString& Part : Parts)
	{
		const FString Longer = Line.IsEmpty() ? Part : Line+TEXT(" ")+Part;
		if (!Line.IsEmpty() && Lines.Num() < Most-1 && Paint.Measure(Longer, Size, Style) > Goal) { Lines.Add(Line); Line = Part; }
		else { Line = Longer; }
	}
	if (!Line.IsEmpty()) { Lines.Add(Line); }
	return Lines;
}

void SpaceHudArt::Speech(const FSpacePaint& Paint, const float Middle, const float Bottom, const FString& Who, const FString& Text, const float Alpha)
{
	if (Alpha <= .01f || Text.IsEmpty()) { return; }
	constexpr float Size = 27.f, Step = 36.f, Small = 18.f;
	const TArray<FString> Lines = Broken(Paint, Text, Size, 860.f, FSpacePaint::Regular);
	float Widest = 0.f;
	for (const FString& Line : Lines) { Widest = FMath::Max(Widest, Paint.Measure(Line, Size)); }
	const float High = Lines.Num()*Step+(Who.IsEmpty() ? 0.f : 27.f);
	const float Top = Bottom-High;
	Shade(Paint, Middle-Widest*.5f, Top, Widest, High, .46f*Alpha, 92.f);
	float Y = Top;
	if (!Who.IsEmpty())
	{
		Words(Paint, Who, Middle, Y, Small, FLinearColor(1.f, .76f, .42f, .95f*Alpha), FSpacePaint::Centre, FSpacePaint::Medium, 20);
		Y += 27.f;
	}
	for (const FString& Line : Lines)
	{
		Words(Paint, Line, Middle, Y, Size, FLinearColor(.97f, .98f, 1.f, .98f*Alpha), FSpacePaint::Centre, FSpacePaint::Regular);
		Y += Step;
	}
}
