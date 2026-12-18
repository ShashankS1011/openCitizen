// Part of SpaceMfdDetail::Panorama. Cells match wyvern_ink.py, including
// a guard band around every die. The cap height is the visible measurement.
// The projected numerals and the inscriptions on the pitch globe are cut
// from the same patterns.
struct FPrint
{
	const FP& P;
	UTexture2D* Ink;

	FPrint(const FP& Paint,const FSpaceMfdTelemetry& Tel) : P(Paint), Ink(Tel.InstrumentInk.Get())
	{
		if (Ink && !Ink->GetResource()) { Ink=nullptr; }
	}

	static int32 Cell(TCHAR C)
	{
		if (C>='0' && C<='9') { return C-'0'; }
		if (C>='A' && C<='Z') { return C-'A'+10; }
		switch (C)
		{
		case '.': return 36;
		case '-': return 37;
		case '+': return 38;
		case '/': return 39;
		case '%': return 40;
		default: return -1;
		}
	}

	static float Advance(TCHAR C)
	{
		switch (C)
		{
		case 'I':
		case '.': return .19f;
		case 'J': return .64f;
		case 'M': return .94f;
		case 'W': return 1.01f;
		case ' ': return .41f;
		case '/': return .60f;
		default: return .80f;
		}
	}

	static float SpanOf(const FString& Word,float Tracking)
	{
		float Size=-Tracking;
		for (int32 I=0; I<Word.Len(); ++I) { Size+=Advance(Word[I])+Tracking; }
		return Size;
	}

	void Stamp(int32 Slot,float CentreX,float Top,float Width,float Cap,const FLinearColor& Dye) const
	{
		// Keep four source texels of gutter outside the quad. Small
		// labels sample two mip levels below the full 64-pixel stamp.
		constexpr float Pad=4.f/512.f;
		const float U=(Slot%8)*.125f+Pad;
		const float V=(Slot/8)*.125f+Pad;
		const float W=1.30f*Width*.875f;
		const float H=1.24f*Cap*.875f;
		P.Picture(Ink,CentreX-.5f*W,Top+.5f*(Cap-H),W,H,Dye,U,V,U+.125f-2*Pad,V+.125f-2*Pad);
	}

	void Print(const FString& Word,float X,float Top,float Cap,const FLinearColor& Dye,
		FP::EAlign Align=FP::Left,float Tracking=.19f,float MaxWidth=1024.f) const
	{
		if (!Ink)
		{
			MfdFitLabel(P,Word,X-(Align==FP::Left ? 0.f : Align==FP::Centre ? .5f : 1.f)*MaxWidth,
				Top-.22f*Cap,MaxWidth,Cap*1.44f,Cap*1.36f,Dye,Align);
			return;
		}
		const float Size=SpanOf(Word,Tracking);
		if (Size<=0.f) { return; }
		const float Unit=FMath::Min(Cap,MaxWidth/Size);
		float Cursor=X-Unit*Size*(Align==FP::Right ? 1.f : Align==FP::Centre ? .5f : 0.f);
		for (int32 I=0; I<Word.Len(); ++I)
		{
			const TCHAR C=Word[I];
			const int32 Index=Cell(C);
			const float Span=Advance(C);
			if (Index>=0)
			{
				const float Width=(C=='I' || C=='.' || C=='/') ? .8f : Span;
				Stamp(Index,Cursor+.5f*Unit*Span,Top,Unit*Width,Cap,Dye);
			}
			Cursor+=Unit*(Span+Tracking);
		}
	}

	// Buttons may also carry a named contact or port. Use the system
	// font for free text and long phrases so the label always fits.
	void Legend(const FString& Word,float X,float Y,float W,float H,float Cap,
		const FLinearColor& Dye,FP::EAlign Align=FP::Left) const
	{
		constexpr float Tracking=.156f;
		bool bFits=Ink && Cap*SpanOf(Word,Tracking)<=W*1.065f;
		for (int32 I=0; bFits && I<Word.Len(); ++I) { bFits=Word[I]==' ' || Cell(Word[I])>=0; }
		if (!bFits)
		{
			MfdFitLabel(P,Word,X,Y,W,H,Cap*1.337f,Dye,Align);
			return;
		}
		const float Anchor=X+W*(Align==FP::Left ? 0.f : Align==FP::Centre ? .5f : 1.f);
		Print(Word,Anchor,Y+.5f*(H-Cap),Cap,Dye,Align,Tracking,W);
	}
};
