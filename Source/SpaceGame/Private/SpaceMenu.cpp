#include "SpaceMenu.h"
#include "SpaceHudArt.h"
#include "SpaceLog.h"

#include "SpacePaint.h"
#include "SpaceUi.h"

namespace
{
	using namespace SpaceUi;

	constexpr float RowH = 50.f;
	constexpr float HeadH = 56.f;

	double Now()
	{
		return FPlatformTime::Seconds();
	}

	/** Words cut short with a mark when they would run past a width. */
	FString Fitted(const FSpacePaint& Paint, const FString& Words, const float Size, const float Wide, const FSpacePaint::EStyle Style = FSpacePaint::Regular)
	{
		if (Wide <= 0.f || Paint.Measure(Words, Size, Style) <= Wide)
		{
			return Words;
		}
		int32 Keep = Words.Len();
		while (Keep > 1 && Paint.Measure(Words.Left(Keep) + TEXT("…"), Size, Style) > Wide)
		{
			Keep -= FMath::Max(1, Keep / 12);
		}
		return Words.Left(Keep).TrimEnd() + TEXT("…");
	}

	// Four greys do nearly all of it. Colour is left for what it says: yours, warm; harm, red; well, green.
	const FLinearColor Bright(.96f, .975f, .99f, 1.f), Plain(.86f, .90f, .94f, .92f), Quiet(.74f, .80f, .86f, .62f), Hair(.80f, .88f, .96f, .11f);

	/** The cyan that rows have if nobody chose a colour is no colour here. */
	bool IsPlain(const FLinearColor& Colour)
	{
		return FMath::Max3(Colour.R, Colour.G, Colour.B)-FMath::Min3(Colour.R, Colour.G, Colour.B) < .22f || (Colour.B > .85f && Colour.G > .78f);
	}
	FLinearColor Toned(const FLinearColor& Colour, const FLinearColor& Otherwise)
	{
		return IsPlain(Colour) ? Fade(Otherwise, FMath::Clamp(Colour.A*1.05f, .55f, 1.f)) : FMath::Lerp(Colour, FLinearColor(1.f, 1.f, 1.f, Colour.A), .16f);
	}

	/** Figures that a page set apart with spaces: "12 t      3 t" is two columns. */
	TArray<FString> Cells(const FString& Words)
	{
		TArray<FString> Out;
		Words.ParseIntoArray(Out, TEXT("   "));
		for (FString& Each : Out) { Each.TrimStartAndEndInline(); }
		Out.RemoveAll([](const FString& Each) { return Each.IsEmpty(); });
		return Out;
	}
	/** Short flags that pages write in capitals ("FITTED") are said quietly here; names and figures stay as they are. */
	FString Calm(const FString& Words)
	{
		int32 Letters = 0;
		bool bSmall = false;
		for (const TCHAR Letter : Words)
		{
			bSmall |= FChar::IsLower(Letter);
			Letters += FChar::IsAlpha(Letter) ? 1 : 0;
		}
		if (!bSmall) { return Letters > 4 ? Proper(Words) : Words; }
		// A place's name inside a line ("Haul 5 t to THE SHOALS"): each run of words in capitals, if one of them is longer than an abbreviation.
		TArray<FString> Parts;
		Words.ParseIntoArray(Parts, TEXT(" "), false);
		const auto Loud = [](const FString& Word)
		{
			int32 Count = 0;
			for (const TCHAR Letter : Word)
			{
				if (FChar::IsLower(Letter) || FChar::IsDigit(Letter)) { return 0; }
				Count += FChar::IsAlpha(Letter) ? 1 : 0;
			}
			return Count > 1 ? Count : 0;
		};
		for (int32 From = 0; From < Parts.Num(); ++From)
		{
			int32 Past = From, Longest = 0;
			for (int32 Count; Past < Parts.Num() && (Count = Loud(Parts[Past])) > 0; ++Past) { Longest = FMath::Max(Longest, Count); }
			if (Longest > 3)
			{
				for (int32 I = From; I < Past; ++I)
				{
					bool bInside = false;
					for (TCHAR& Letter : Parts[I])
					{
						if (bInside) { Letter = FChar::ToLower(Letter); }
						bInside = FChar::IsAlpha(Letter) || Letter == TCHAR('\'') || Letter == TCHAR(0x2019);
					}
				}
			}
			From = FMath::Max(From, Past-1);
		}
		return FString::Join(Parts, TEXT(" "));
	}
	/** Parts of a line that a page set apart with a wide slash or wide spaces stand apart by a dot. */
	FString Joined(const FString& Words)
	{
		TArray<FString> Parts;
		Words.Replace(TEXT("    /    "), TEXT("    ")).ParseIntoArray(Parts, TEXT("    "));
		for (FString& Each : Parts) { Each.TrimStartAndEndInline(); }
		return FString::Join(Parts, TEXT("  ·  "));
	}
	constexpr float CellGap = 34.f;
	/** Widths of a list's columns, counted from the right, so that every row's figures stand under each other. */
	void Widen(TArray<float>& Widths, const FSpacePaint& Paint, const FString& Words, const float Size)
	{
		const TArray<FString> Parts = Cells(Words);
		if (Parts.Num() < 2) { return; }
		for (int32 I = 0; I < Parts.Num(); ++I)
		{
			if (Widths.Num() <= I) { Widths.Add(0.f); }
			Widths[I] = FMath::Max(Widths[I], Paint.Measure(Parts[Parts.Num()-1-I], Size, FSpacePaint::Medium));
		}
	}
	/** Draws columns that end at Right (or measures them, if told not to draw). Returns their width. */
	float Columns(const FSpacePaint& Paint, const FString& Words, const float Right, const float Y, const float Size, const FLinearColor& Colour,
		const TArray<float>& Widths, const bool bDraw = true, const bool bHead = false)
	{
		const TArray<FString> Parts = Cells(Words);
		if (Parts.IsEmpty()) { return 0.f; }
		if (Parts.Num() == 1)
		{
			const FString One = bHead ? Sentence(Parts[0]) : Calm(Parts[0]);
			if (bDraw) { Paint.Text(One, Right, Y, Size, Colour, FSpacePaint::Right, FSpacePaint::Medium); }
			return Paint.Measure(One, Size, FSpacePaint::Medium);
		}
		float Past = 0.f;
		for (int32 I = 0; I < Parts.Num(); ++I)
		{
			const FString& One = Parts[Parts.Num()-1-I];
			if (bDraw) { Paint.Text(bHead ? Sentence(One) : One, Right-Past, Y, Size, Colour, FSpacePaint::Right, FSpacePaint::Medium); }
			Past += (Widths.IsValidIndex(I) ? Widths[I] : 0.f)+(I+1 < Parts.Num() ? CellGap : 0.f);
		}
		return Past;
	}

	float Ease(const double T)
	{
		const float X = static_cast<float>(FMath::Clamp(T, 0.0, 1.0));
		return 1.f - (1.f - X) * (1.f - X) * (1.f - X);
	}
}

const SpacePad::FResult& FSpaceMenu::ReadPad(const SpacePad::FInput& Input, double Seconds, bool bShuttleCard)
{
	using SpacePad::ESurface;
	Pad = Controller.Read(Input,bShuttleCard ? ESurface::ShuttleCard : IsOpen() ? ESurface::Menu : ESurface::World,Seconds);
	ReadAt = GFrameCounter;
	if (Pad.Active) { bPadHints = true; }
	return Pad;
}

const SpacePad::FResult* FSpaceMenu::CurrentPad() const
{
	return ReadAt == GFrameCounter ? &Pad : nullptr;
}

void FSpaceMenu::ApplyPad(SpacePad::EAction Action)
{
	if (!IsOpen()) { return; }
	using SpacePad::EAction;
	switch (Action)
	{
	case EAction::Up: Move(-1); break;
	case EAction::Down: Move(1); break;
	case EAction::Left: Left(); break;
	case EAction::Right: Right(); break;
	case EAction::Back: Back(); break;
	case EAction::Choose: Pick(); break;
	case EAction::History: if (!Shown.SpokenLine.IsEmpty()) { ToggleHistory(); } break;
	case EAction::Replay: if (!Shown.SpokenLine.IsEmpty()) { RepeatReply(); } break;
	case EAction::Previous: if (Reading()) { Left(); } else { StepTab(-1); } break;
	case EAction::Next: if (Reading()) { Right(); } else { StepTab(1); } break;
	default: break;
	}
}

void FSpaceMenu::ClearHistory()
{
	Transcript.Reset();
	Prompt.Reset();
	ReadingAt = INDEX_NONE;
	ConversationKeys.Reset();
}

bool FSpaceMenu::RepeatReply() const
{
	return !Reading() && Shown.Replay && Shown.Replay();
}

bool FSpaceMenu::ToggleHistory()
{
	if (Shown.bHandingOver || Shown.bIntroducing || Exchanges() < 2) { return false; }
	ReadingAt = Reading() ? INDEX_NONE : Exchanges() - 2;
	Controller.ChangedPage();
	RowBoxes.Reset();
	ConversationKeys.Reset();
	return true;
}

void FSpaceMenu::Open(FBuilder Page)
{
	ClearHistory();
	Stack.Reset();
	Cursors.Reset();
	OpenedAt = Now();
	Push(MoveTemp(Page));
}

void FSpaceMenu::Push(FBuilder Page)
{
	Stack.Add(MoveTemp(Page));
	Cursors.Add(0);
	Rebuild();
	// Start on the first row that can be chosen.
	Cursors.Last() = -1;
	Move(1);
	Fresh();
}

void FSpaceMenu::Back()
{
	if (Reading()) { ToggleHistory(); return; }
	if (Stack.Num() > 0)
	{
		Stack.Pop();
		Cursors.Pop();
		Rebuild();
		Fresh();
	}
}

void FSpaceMenu::Close()
{
	ClearHistory();
	Stack.Reset();
	Cursors.Reset();
	Shown = FSpaceMenuPage();
}

void FSpaceMenu::Fresh()
{
	Controller.ChangedPage();
	PageAt = Now();
	Scroll[0] = Scroll[1] = 0.f;
}

void FSpaceMenu::Rebuild()
{
	Shown = FSpaceMenuPage();
	if (Stack.Num() > 0)
	{
		// (A copy is called: a page may close the menu or open another from inside itself.)
		const FBuilder Build = Stack.Last();
		Build(Shown);
		if (Cursors.Num() > 0)
		{
			Cursors.Last() = FMath::Clamp(Cursors.Last(), -1, FMath::Max(Shown.Rows.Num() - 1, 0));
			// What the cursor was on may have gone (sold, taken): the nearest row that can be chosen.
			if (Shown.Rows.IsValidIndex(Cursors.Last()) && !Shown.Rows[Cursors.Last()].CanChoose())
			{
				const int32 Was = Cursors.Last();
				Move(1);
				if (Cursors.Last() < Was || !Shown.Rows[Cursors.Last()].CanChoose())
				{
					Cursors.Last() = Was;
					Move(-1);
				}
			}
		}
	}
	ConversationKeys.Reset();
	RowBoxes.Reset();
	TabBoxes.Reset();
	if (Shown.SpokenLine.IsEmpty())
	{
		ClearHistory();
	}
	else if (!Shown.bIntroducing && (Transcript.IsEmpty() || !Prompt.IsEmpty() || Transcript.Last().Reply != Shown.SpokenLine))
	{
		ReadingAt = INDEX_NONE;
		if (Transcript.Num() == 16) { Transcript.RemoveAt(0); }
		Transcript.Add(FExchange{MoveTemp(Prompt), Shown.SpokenLine});
	}
	Prompt.Reset();
}

void FSpaceMenu::Move(const int32 Step)
{
	if (Reading())
	{
		ReadingAt = FMath::Clamp(ReadingAt + Step, 0, Exchanges() - 2);
		return;
	}
	if (!IsOpen() || Shown.Rows.IsEmpty())
	{
		return;
	}
	int32 At = Cursors.Last();
	const int32 Column = Shown.bTwoPane && Shown.Rows.IsValidIndex(At) ? Shown.Rows[At].Column : -1;
	for (int32 Tries = 0; Tries < Shown.Rows.Num(); ++Tries)
	{
		At = (At + Step + Shown.Rows.Num()) % Shown.Rows.Num();
		if (Shown.Rows[At].CanChoose() && (Column < 0 || Shown.Rows[At].Column == Column))
		{
			Cursors.Last() = At;
			return;
		}
	}
}

bool FSpaceMenu::Find(const FString& Starts)
{
	for (int32 Index = 0; Index < Shown.Rows.Num(); ++Index)
	{
		if (Shown.Rows[Index].CanChoose() && Shown.Rows[Index].Left.StartsWith(Starts))
		{
			Cursors.Last() = Index;
			return true;
		}
	}
	return false;
}

bool FSpaceMenu::PickResponse(const int32 Index)
{
	if (!IsOpen() || Reading() || Shown.SpokenLine.IsEmpty() || !Shown.Rows.IsValidIndex(Index) || !Shown.Rows[Index].Act)
	{
		return false;
	}
	Cursors.Last() = Index;
	Pick();
	return true;
}

void FSpaceMenu::Pick()
{
	if (IsOpen() && !Reading() && Shown.Rows.IsValidIndex(Cursor()) && Shown.Rows[Cursor()].Act)
	{
		if (!Shown.SpokenLine.IsEmpty()) { Prompt = Shown.Rows[Cursor()].Left; }
		const TFunction<void()> Do = Shown.Rows[Cursor()].Act;
		const int32 Depth = Stack.Num();
		Do();
		// The same page again, as things now stand (unless the choice went somewhere else).
		if (Stack.Num() == Depth)
		{
			Rebuild();
		}
	}
}

void FSpaceMenu::Left()
{
	if (Reading()) { Move(-1); return; }
	if (!IsOpen() || !Shown.Rows.IsValidIndex(Cursor()))
	{
		return;
	}
	if (Shown.Rows[Cursor()].ActLeft)
	{
		const TFunction<void()> Do = Shown.Rows[Cursor()].ActLeft;
		Do();
		Rebuild();
	}
	else if (Shown.bTwoPane && Shown.Rows[Cursor()].Column == 1)
	{
		// Across to the other pane, to the row nearest the same height.
		int32 Nth = 0;
		for (int32 Index = 0; Index < Cursor(); ++Index)
		{
			Nth += Shown.Rows[Index].Column == 1 && Shown.Rows[Index].CanChoose() ? 1 : 0;
		}
		int32 Best = -1;
		for (int32 Index = 0; Index < Shown.Rows.Num(); ++Index)
		{
			if (Shown.Rows[Index].Column == 0 && Shown.Rows[Index].CanChoose())
			{
				Best = Index;
				if (Nth-- <= 0)
				{
					break;
				}
			}
		}
		Cursors.Last() = Best >= 0 ? Best : Cursors.Last();
	}
}

void FSpaceMenu::Right()
{
	if (Reading()) { Move(1); return; }
	if (!IsOpen() || !Shown.Rows.IsValidIndex(Cursor()))
	{
		return;
	}
	if (Shown.Rows[Cursor()].ActRight)
	{
		const TFunction<void()> Do = Shown.Rows[Cursor()].ActRight;
		Do();
		Rebuild();
	}
	else if (Shown.bTwoPane && Shown.Rows[Cursor()].Column == 0)
	{
		int32 Nth = 0;
		for (int32 Index = 0; Index < Cursor(); ++Index)
		{
			Nth += Shown.Rows[Index].Column == 0 && Shown.Rows[Index].CanChoose() ? 1 : 0;
		}
		int32 Best = -1;
		for (int32 Index = 0; Index < Shown.Rows.Num(); ++Index)
		{
			if (Shown.Rows[Index].Column == 1 && Shown.Rows[Index].CanChoose())
			{
				Best = Index;
				if (Nth-- <= 0)
				{
					break;
				}
			}
		}
		Cursors.Last() = Best >= 0 ? Best : Cursors.Last();
	}
}

void FSpaceMenu::StepTab(const int32 Step)
{
	if (IsOpen() && Shown.Tabs.Num() > 1 && Shown.OnTab)
	{
		const TFunction<void(int32)> Do = Shown.OnTab;
		Do((Shown.Tab + Step + Shown.Tabs.Num()) % Shown.Tabs.Num());
		Rebuild();
		Cursors.Last() = -1;
		Move(1);
		Fresh();
	}
}

bool FSpaceMenu::Tab(const FString& Starts)
{
	if (!IsOpen() || !Shown.OnTab)
	{
		return false;
	}
	for (int32 Index = 0; Index < Shown.Tabs.Num(); ++Index)
	{
		if (Shown.Tabs[Index].StartsWith(Starts, ESearchCase::IgnoreCase))
		{
			const TFunction<void(int32)> Do = Shown.OnTab;
			Do(Index);
			Rebuild();
			Cursors.Last() = -1;
			Move(1);
			Fresh();
			return true;
		}
	}
	return false;
}

void FSpaceMenu::Hover(const FVector2D& At)
{
	if (!IsOpen())
	{
		return;
	}
	for (const TPair<FBox2D, int32>& Box : RowBoxes)
	{
		if (Box.Key.IsInside(At) && Shown.Rows.IsValidIndex(Box.Value) && Shown.Rows[Box.Value].CanChoose())
		{
			Cursors.Last() = Box.Value;
			return;
		}
	}
}

bool FSpaceMenu::Press(const FVector2D& At)
{
	if (!IsOpen())
	{
		return false;
	}
	for (const auto& Button : ConversationKeys)
	{
		if (!Button.Key.IsInside(At)) { continue; }
		switch (Button.Value)
		{
		case EConversationKey::Reply: Pick(); break;
		case EConversationKey::Repeat: RepeatReply(); break;
		case EConversationKey::History: ToggleHistory(); break;
		case EConversationKey::Earlier: Move(-1); break;
		case EConversationKey::Later: Move(1); break;
		case EConversationKey::Leave: Back(); break;
		}
		return true;
	}
	if (Reading()) { return false; }
	for (const TPair<FBox2D, int32>& Box : TabBoxes)
	{
		if (Box.Key.IsInside(At) && Shown.OnTab)
		{
			StepTab(Box.Value - Shown.Tab);
			return true;
		}
	}
	for (const TPair<FBox2D, int32>& Box : RowBoxes)
	{
		if (Box.Key.IsInside(At) && Shown.Rows.IsValidIndex(Box.Value) && Shown.Rows[Box.Value].CanChoose())
		{
			Cursors.Last() = Box.Value;
			const FSpaceMenuRow& Row = Shown.Rows[Box.Value];
			// A row that only buys and sells: the right half of it buys, the left half sells.
			if (!Row.Act && (Row.ActLeft || Row.ActRight))
			{
				At.X > Box.Key.GetCenter().X ? Right() : Left();
			}
			else
			{
				Pick();
			}
			return true;
		}
	}
	return false;
}

// --- drawing ----------------------------------------------------------------------------------

void FSpaceMenu::Draw(const FSpacePaint& Paint, const float W, const float H) const
{
	RowBoxes.Reset();
	TabBoxes.Reset();
	ConversationKeys.Reset();
	if (!IsOpen())
	{
		return;
	}
	using FP = FSpacePaint;
	const double Time = Now();
	const float Up = Ease((Time - OpenedAt) / 0.22);
	const float In = Ease((Time - PageAt) / 0.2);
	const FLinearColor Accent = Shown.Accent;
	const FMenuLook Look;

	if (!Shown.SpokenLine.IsEmpty())
	{
		// Keep the lens and the speaker visible. Keyboard and mouse share
		// this exact layout, including after a change of resolution.
		const float Margin = FMath::Min(96.f, W * 0.049f);
		const bool bNarrow = W < 1230.f;
		if (Shown.bHandingOver)
		{
			// Keep the slide, receiving hand and lid clear of the caption.
			const float Baseline = H - (bNarrow ? 151.f : 126.f);
			const float Space = FMath::Max(258.f, W - 2.f * Margin - 153.f);
			Gradient(Paint, 0.f, Baseline-55.f, W, H-Baseline+55.f, FLinearColor(0.f,0.f,0.f,0.f),
				FLinearColor(.003f,.007f,.013f,.91f*Up));
			Label(Paint, Fitted(Paint, Shown.Title, 18.f, Space), Margin, Baseline, 18.f, Fade(Accent,Up));
			Wrapped(Paint,Shown.SpokenLine,Margin,Baseline+31.f,Space,bNarrow ? 22.f : 25.f,
				Fade(Ink,Up),1.19f,FP::Regular,bNarrow ? 4 : 3);
			Key(Paint,UsingPad() ? TEXT("B") : TEXT("Esc"),TEXT("Leave"),W-Margin-122.f,H-71.f,Up);
			return;
		}
		const float ListW = bNarrow ? W - Margin * 2.f : FMath::Min(584.f, W * 0.39f);
		const float X = W - ListW - Margin;
		const float Step = bNarrow ? 51.f : 62.f;
		const float Base = H - 92.f;
		const int32 Visible = FMath::Min(Shown.Rows.Num(), bNarrow ? 13 : 14);
		const int32 First = FMath::Clamp(Cursor() - Visible + 1, 0, Shown.Rows.Num() - Visible);
		const float Top = Base - (Reading() ? 546.f : Step * Visible) + 8.f * (1.f - In);
		const float PhotoH = Shown.Art && !Reading() ? FMath::Min(Top - (bNarrow?248.f:45.f), ListW*.625f + 76.f) : 0.f;
		const float CaptionY = bNarrow ? Top - 207.f - FMath::Max(0.f,PhotoH) : H - 268.f;
		const float CaptionW = bNarrow ? ListW : FMath::Min(845.f, X - Margin - 48.f);
		Gradient(Paint, 0.f, CaptionY - 135.f, W, H - CaptionY + 135.f,
			FLinearColor(0.f, 0.004f, 0.012f, 0.f), FLinearColor(0.002f, 0.007f, 0.011f, 0.97f * Up));
		Gradient(Paint, 0.f, CaptionY - 96.f, W, 130.f, FLinearColor(0.f, 0.f, 0.f, 0.f), FLinearColor(0.f, 0.f, 0.f, 0.43f * Up));
		Paint.Rect(0.f, CaptionY + 34.f, W, H - CaptionY, FLinearColor(0.f, 0.f, 0.f, 0.43f * Up));
		Label(Paint, Shown.Subtitle, Margin, CaptionY, 17.f, Fade(Accent, Up));
		Paint.Text(Fitted(Paint, Shown.Title, 34.f, CaptionW, FP::Bold), Margin, CaptionY + 30.f, 34.f, Fade(Ink, Up), FP::Left, FP::Bold);
		Wrapped(Paint, Shown.SpokenLine, Margin, CaptionY + 83.f, CaptionW, bNarrow ? 22.f : 26.f,
			Fade(Ink, Up), 1.3f, FP::Regular, bNarrow ? 4 : 5);

		float AtX = X;
		const auto Command = [&](const EConversationKey Action, const TCHAR* Letter, const TCHAR* Words)
		{
			const float Y = Base + 16.f;
			const float Run = Key(Paint, Letter, Words, AtX, Y, Up);
			ConversationKeys.Emplace(FBox2D(FVector2D(AtX-4.f,Y-6.f),FVector2D(AtX+Run+4.f,Y+35.f)),Action);
			AtX += Run + FMath::Min(40.f, ListW * .046f);
		};
		if (Reading())
		{
			const FExchange& Earlier = Transcript[ReadingAt];
			const float L = X + 28.f;
			const float Span = ListW - 56.f;
			SpaceHudArt::Round(Paint, X, Top, ListW, Base-Top, 14.f, FLinearColor(.006f,.010f,.015f,.86f*Up));
			Label(Paint, TEXT("Earlier"), L, Top+20.f, 17.f, Fade(Bright, Up));
			Paint.Text(FString::Printf(TEXT("%d / %d"), ReadingAt+1, Exchanges()-1),
				X+ListW-27.f, Top+20.f, 18.f, Fade(Quiet, Up), FP::Right, FP::Medium);
			Paint.Rect(L, Top+59.f, Span, 1.f, Fade(Hair, Up));
			float Y = Top + 87.f;
			if (!Earlier.Prompt.IsEmpty())
			{
				Label(Paint, TEXT("You"), L, Y, 16.f, Fade(Glass, Up));
				Y += 31.f;
				Y += Wrapped(Paint, Earlier.Prompt, L, Y, Span, 21.f, Fade(InkDim, Up), 1.25f, FP::Regular, 3) + 30.f;
			}
			Label(Paint, Shown.Title, L, Y, 16.f, Fade(Accent, Up));
			Y += 31.f;
			Wrapped(Paint, Earlier.Reply, L, Y, Span, 22.f, Fade(Ink, Up), 1.29f,
				FP::Regular, FMath::Max(1, FMath::FloorToInt((Base-Y-16.f)/28.38f)));
			if (ReadingAt > 0) { Command(EConversationKey::Earlier, UsingPad() ? TEXT("LB") : TEXT("Q"), TEXT("Older")); }
			if (ReadingAt < Exchanges()-2) { Command(EConversationKey::Later, UsingPad() ? TEXT("RB") : TEXT("E"), TEXT("Newer")); }
			Command(EConversationKey::History, UsingPad() ? TEXT("B") : TEXT("H"), TEXT("Back"));
			return;
		}
		if (Shown.Art && PhotoH>115.f) { Shown.Art(Paint,X,Top-PhotoH-6.f,ListW,PhotoH,Cursor()); }
		for (int32 I = First; I < First + Visible; ++I)
		{
			const FSpaceMenuRow& Row = Shown.Rows[I];
			const float Y = Top + Step * (I-First);
			const bool bHot = I == Cursor();
			const float Height = Step - 5.f;
			SpaceHudArt::Round(Paint, X, Y, ListW, Height, 9.f, bHot ? FLinearColor(.90f, .94f, .97f, .94f*Up) : FLinearColor(.012f, .018f, .025f, .62f*Up));
			const float Centre = Y + Height * 0.5f;
			const FString Legend = UsingPad() ? FString(bHot ? TEXT("A") : TEXT("")) : I < 10 ? FString::FromInt((I + 1) % 10) : FString();
			const FLinearColor Dark(.014f, .020f, .027f, 1.f);
			Paint.Text(Legend, X + 29.f, Centre - 11.f, 18.f, Fade(bHot ? Fade(Dark, .62f) : Quiet, Up), FP::Centre, FP::Medium);
			const float TagW = Row.Right.IsEmpty() ? 0.f : Paint.Measure(Row.Right, 18.f, FP::Medium) + 20.f;
			Paint.Text(Fitted(Paint, Row.Left, 21.f, ListW - 82.f - TagW, FP::Medium), X + 55.f, Centre - 13.f, 21.f, Fade(bHot ? Dark : Bright, Up), FP::Left, FP::Medium);
			Paint.Text(Row.Right, X + ListW - 19.f, Centre - 11.f, 18.f, Fade(bHot ? Fade(Dark, .75f) : Quiet, Up), FP::Right, FP::Medium);
			RowBoxes.Emplace(FBox2D(FVector2D(X, Y), FVector2D(X + ListW, Y + Height)), I);
		}
		Command(EConversationKey::Reply, UsingPad() ? TEXT("A") : TEXT("F"), TEXT("Reply"));
		if (Shown.Replay) { Command(EConversationKey::Repeat, UsingPad() ? TEXT("X") : TEXT("R"), TEXT("Repeat")); }
		if (Exchanges() > 1) { Command(EConversationKey::History, UsingPad() ? TEXT("Y") : TEXT("H"), TEXT("History")); }
		Command(EConversationKey::Leave, UsingPad() ? TEXT("B") : TEXT("Esc"), TEXT("Leave"));
		return;
	}

	// The view behind stays, dark and quiet: no frame, nothing boxed. White words, hairlines, one light behind the chosen row.
	const FLinearColor Lit = IsPlain(Accent) ? FLinearColor(.62f, .88f, 1.f, 1.f) : Accent;
	Paint.Rect(0.f, 0.f, W, H, FLinearColor(.006f, .009f, .013f, .83f*Up));
	Gradient(Paint, 0.f, 0.f, W*.62f, H, FLinearColor(0.f, .002f, .004f, .42f*Up), FLinearColor(0.f, .002f, .004f, 0.f), true);
	Gradient(Paint, 0.f, H-190.f, W, 190.f, FLinearColor(0.f, 0.f, 0.f, 0.f), FLinearColor(0.f, 0.f, 0.f, .38f*Up));

	const float SW = FMath::Min(W-144.f, 1700.f);
	const float SX = (W-SW)*.5f;
	const float Settle = (1.f-Up)*12.f;
	const bool bTabs = Shown.Tabs.Num() > 0;

	// --- the top line: where one can go, and at the right what one has.
	const float LineY = 54.f;
	float StatusX = SX+SW;
	TArray<FString> Chips;
	Shown.Status.ParseIntoArray(Chips, TEXT("    "));
	for (int32 Index = Chips.Num()-1; Index >= 0; --Index)
	{
		const FString Words = Sentence(Chips[Index].TrimStartAndEnd());
		StatusX -= Paint.Measure(Words, 20.f, FP::Medium);
		Paint.Text(Words, StatusX, LineY, 20.f, Fade(Index == 0 ? Bright : Quiet, Up), FP::Left, FP::Medium);
		if (Index > 0) { Paint.Rect(StatusX-19.f, LineY+3.f, 1.f, 18.f, Fade(Hair, 2.f*Up)); }
		StatusX -= 38.f;
	}
	if (bTabs)
	{
		const TCHAR* Before = UsingPad() ? TEXT("LB") : TEXT("Q");
		const TCHAR* After = UsingPad() ? TEXT("RB") : TEXT("E");
		float Words = 0.f;
		for (const FString& Each : Shown.Tabs) { Words += Paint.Measure(Sentence(Each), 21.f, FP::Medium); }
		// The room between the names gives way first when there are many of them.
		const float Between = FMath::Clamp((StatusX-SX-120.f-Words)/FMath::Max(Shown.Tabs.Num(), 1), 16.f, 38.f);
		float TabX = SX;
		TabX += Key(Paint, Before, FString(), TabX, LineY-2.f, .72f*Up)+22.f;
		for (int32 Index = 0; Index < Shown.Tabs.Num(); ++Index)
		{
			const bool bOn = Index == Shown.Tab;
			const FString Name = Sentence(Shown.Tabs[Index]);
			const float Wide = Paint.Measure(Name, 21.f, FP::Medium);
			Paint.Text(Name, TabX, LineY-1.f, 21.f, Fade(bOn ? Bright : Quiet, Up), FP::Left, FP::Medium);
			if (bOn)
			{
				const float Grown = Wide*(.35f+.65f*In);
				SpaceHudArt::Round(Paint, TabX+(Wide-Grown)*.5f, LineY+38.f, Grown, 3.f, 1.5f, Fade(Lit, Up));
			}
			TabBoxes.Add(TPair<FBox2D, int32>(FBox2D(FVector2D(TabX-Between*.5f, LineY-14.f), FVector2D(TabX+Wide+Between*.5f, LineY+44.f)), Index));
			TabX += Wide+Between;
		}
		Key(Paint, After, FString(), TabX+22.f-Between, LineY-2.f, .72f*Up);
		Paint.Rect(SX, LineY+41.f, SW, 1.f, Fade(Hair, Up));
	}

	// --- the title.
	const float TitleY = (bTabs ? 128.f : 50.f)+Settle;
	const float TitleWide = bTabs ? SW : StatusX-SX-20.f;
	Paint.Text(Fitted(Paint, Proper(Shown.Title), 44.f, TitleWide, FP::Light), SX-2.f, TitleY, 44.f, Fade(Bright, Up), FP::Left, FP::Light);
	Paint.Text(Fitted(Paint, Joined(Shown.Subtitle), 19.f, SW), SX, TitleY+60.f, 19.f, Fade(Quiet, Up));
	const float BodyY = TitleY+(Shown.Subtitle.IsEmpty() ? 74.f : 104.f);

	const float FootY = H-78.f;
	const float BodyH = FootY-BodyY-30.f;
	const bool bCard = Shown.Rows.IsValidIndex(Cursor()) && Shown.Rows[Cursor()].Detail.IsSet();
	bool bAnyCard = false;
	bool bAnyGlyph = false;
	for (const FSpaceMenuRow& Row : Shown.Rows)
	{
		bAnyCard = bAnyCard || Row.Detail.IsSet();
		bAnyGlyph = bAnyGlyph || !Row.Glyph.IsEmpty();
	}
	const float SideW = (Shown.Art || bAnyCard) ? FMath::Min(590.f, SW*.36f) : 0.f;
	const float ListW = SW-(SideW > 0.f ? SideW+56.f : 0.f);

	// --- the rows, in one pane or two.
	const double Since = FMath::Clamp(Time-DrawnAt, 0.0, .25);
	const bool bNew = Time-DrawnAt > .25 || Time-PageAt < .02;
	DrawnAt = Time;
	const int32 Panes = Shown.bTwoPane ? 2 : 1;
	const float PaneW = Shown.bTwoPane ? (ListW-56.f)*.5f : ListW;
	FString Hint;
	for (int32 Pane = 0; Pane < Panes; ++Pane)
	{
		const float PX = SX+Pane*(PaneW+56.f);
		float PY = BodyY;
		float PH = BodyH;
		if (Shown.bTwoPane)
		{
			Paint.Text(Sentence(Shown.PaneTitles[Pane]), PX, PY, 23.f, Fade(Bright, Up), FP::Left, FP::Medium);
			Paint.Text(Shown.PaneNotes[Pane], PX+PaneW, PY+3.f, 19.f, Fade(Quiet, Up), FP::Right, FP::Medium);
			Paint.Rect(PX, PY+42.f, PaneW, 1.f, Fade(Hair, 1.6f*Up));
			PY += 50.f;
			PH -= 50.f;
		}
		// How tall the pane's rows are in all, where the cursor's row falls, and how wide its columns are.
		float Tall = 0.f;
		float CursorTop = -1.f;
		TArray<float> MidCells, RightCells;
		for (int32 Index = 0; Index < Shown.Rows.Num(); ++Index)
		{
			const FSpaceMenuRow& Row = Shown.Rows[Index];
			if (Shown.bTwoPane && Row.Column != Pane) { continue; }
			if (Index == Cursor() && !Row.bHeading) { CursorTop = Tall; }
			Tall += Row.bHeading ? HeadH : RowH;
			if (!Shown.bTwoPane) { Widen(MidCells, Paint, Row.Mid, 19.f); }
			Widen(RightCells, Paint, Row.Right, 20.f);
		}
		float& Scrolled = Scroll[Pane];
		if (CursorTop >= 0.f)
		{
			Scrolled = FMath::Clamp(Scrolled, CursorTop+RowH*2.f-PH, FMath::Max(CursorTop-RowH, 0.f));
		}
		Scrolled = FMath::Clamp(Scrolled, 0.f, FMath::Max(Tall-PH, 0.f));
		const float LeftPad = bAnyGlyph ? 44.f : 0.f;
		const float MidX = PX+PaneW*.68f;

		// The light behind the chosen row glides to it, and reaches a little past the words on either side.
		if (CursorTop >= 0.f && Shown.Rows.IsValidIndex(Cursor()) && Shown.Rows[Cursor()].CanChoose())
		{
			float& At = Mark[Pane];
			At = bNew || At < 0.f || FMath::Abs(At-CursorTop) > PH ? CursorTop : FMath::Lerp(CursorTop, At, FMath::Exp(static_cast<float>(-Since*24.)));
			const float Top = PY-Scrolled+At;
			if (Top > PY-2.f && Top+RowH < PY+PH+2.f)
			{
				SpaceHudArt::Round(Paint, PX-20.f, Top+1.f, PaneW+40.f, RowH-2.f, 9.f, FLinearColor(.84f, .92f, 1.f, .105f*Up));
				SpaceHudArt::Round(Paint, PX-20.f, Top+13.f, 3.f, RowH-26.f, 1.5f, Fade(Lit, Up));
			}
		}
		else { Mark[Pane] = -1.f; }

		float Y = PY-Scrolled;
		int32 Drawn = 0;
		bool bRuled = true;
		for (int32 Index = 0; Index < Shown.Rows.Num(); ++Index)
		{
			const FSpaceMenuRow& Row = Shown.Rows[Index];
			if (Shown.bTwoPane && Row.Column != Pane) { continue; }
			const float High = Row.bHeading ? HeadH : RowH;
			const float Top = Y;
			Y += High;
			if (Top < PY-1.f || Top+High > PY+PH+1.f) { continue; }
			// Rows come in one after another when a page opens.
			const float Seen = Up*FMath::Clamp(static_cast<float>((Time-PageAt-.010*Drawn)/.16), 0.f, 1.f);
			++Drawn;
			if (Row.bHeading)
			{
				const float Foot = Top+High-31.f;
				Paint.Text(Sentence(Row.Left), PX, Foot, 17.f, Fade(Quiet, Seen), FP::Left, FP::Medium);
				if (!Shown.bTwoPane) { Columns(Paint, Row.Mid, MidX, Foot, 17.f, Fade(Quiet, Seen), MidCells, true, true); }
				Columns(Paint, Row.Right, PX+PaneW, Foot, 17.f, Fade(Quiet, Seen), RightCells, true, true);
				Paint.Rect(PX, Top+High-2.f, PaneW, 1.f, Fade(Hair, 1.6f*Seen));
				bRuled = true;
				continue;
			}
			const bool bOn = Index == Cursor() && Row.CanChoose();
			const bool bCan = Row.CanChoose();
			if (!bRuled) { Paint.Rect(PX, Top, PaneW, 1.f, Fade(Hair, .55f*Seen)); }
			bRuled = false;
			if (Index == Cursor()) { Hint = Row.Hint; }
			RowBoxes.Add(TPair<FBox2D, int32>(FBox2D(FVector2D(PX-20.f, Top), FVector2D(PX+PaneW+20.f, Top+High)), Index));
			const float Weight = bOn ? 1.f : bCan ? .94f : .74f;
			const FLinearColor Name = Fade(bOn ? Bright : Toned(Row.Right.IsEmpty() ? Row.Colour : FLinearColor(1.f, 1.f, 1.f, Row.Colour.A), Plain), Weight*Seen);
			const FLinearColor Figure = Fade(Toned(Row.Colour, bOn ? Bright : Plain), Weight*Seen);
			const float Base = Top+High*.5f;
			if (!Row.Glyph.IsEmpty())
			{
				Glyph(Paint, Row.Glyph, PX+2.f, Base-12.f, 24.f, Fade(Toned(Row.Colour, bOn ? Bright : Quiet), Seen), 1.5f);
			}
			// With a bar under them the figures stand a little higher.
			const float Raise = Row.Meter >= 0.0 ? 5.f : 0.f;
			const float RightWide = Columns(Paint, Row.Right, PX+PaneW, Base-12.5f-Raise, 20.f, Figure, RightCells);
			const float MidWide = Shown.bTwoPane ? 0.f : Columns(Paint, Row.Mid, MidX, 0.f, 19.f, Figure, MidCells, false);
			const float NameX = PX+LeftPad;
			if (MidWide > 0.f)
			{
				// What stands in the middle gives way to the figures at the right, and takes at most half of the row.
				const float End = FMath::Min(MidX, PX+PaneW-RightWide-36.f);
				if (Cells(Row.Mid).Num() > 1) { Columns(Paint, Row.Mid, End, Base-12.f, 19.f, Fade(Quiet, 1.25f*Weight*Seen), MidCells); }
				else { Paint.Text(Fitted(Paint, Calm(Row.Mid), 19.f, (End-NameX)*.62f, FP::Regular), End, Base-12.f, 19.f, Fade(Quiet, 1.25f*Weight*Seen), FP::Right); }
			}
			const float Room = (Shown.bTwoPane || MidWide <= 0.f ? PX+PaneW-RightWide : FMath::Min(MidX, PX+PaneW-RightWide-36.f)-FMath::Min(MidWide, (MidX-NameX)*.62f))-NameX-24.f;
			Paint.Text(Fitted(Paint, Calm(Row.Left), 21.5f, Room, FP::Medium), NameX, Base-13.5f, 21.5f, Name, FP::Left, FP::Medium);
			if (Row.Meter >= 0.0)
			{
				Meter(Paint, PX+PaneW-130.f, Top+High-13.f, 130.f, 3.f, Row.Meter, Fade(Toned(Row.MeterColour, Lit), Seen));
			}
		}
		// More above or below than fits: a thin bar at the side says where.
		if (Tall > PH+1.f)
		{
			const float BarX = PX+PaneW+(Shown.bTwoPane || SideW > 0.f ? 25.f : 28.f);
			SpaceHudArt::Round(Paint, BarX, PY, 3.f, PH, 1.5f, FLinearColor(.85f, .92f, 1.f, .08f*Up));
			SpaceHudArt::Round(Paint, BarX, PY+PH*Scrolled/Tall, 3.f, PH*PH/Tall, 1.5f, FLinearColor(.85f, .92f, 1.f, .46f*Up));
		}
	}

	// --- beside the list: the page's own drawing, or what there is to say of the row the cursor is on.
	if (SideW > 0.f)
	{
		const float CX = SX+SW-SideW;
		if (bCard || Shown.Art) { Card(Paint, CX, BodyY, SideW, BodyH, Lit, Up); }
		if (bCard)
		{
			const FSpaceMenuDetail& Detail = Shown.Rows[Cursor()].Detail;
			const FLinearColor Tone = Toned(Detail.Accent, Lit);
			const float Pad = 34.f;
			const float L = CX+Pad, Span = SideW-Pad*2.f;
			Glyph(Paint, Detail.Glyph.IsEmpty() ? FString(TEXT("box")) : Detail.Glyph, L, BodyY+Pad, 76.f, Fade(Tone, Up), 2.2f);
			float Down = BodyY+Pad+100.f;
			if (!Detail.Kind.IsEmpty())
			{
				Paint.Text(Sentence(Calm(Joined(Detail.Kind))), L, Down, 17.f, Fade(Quiet, Up), FP::Left, FP::Medium);
				Down += 27.f;
			}
			Down += Wrapped(Paint, Calm(Detail.Title), L, Down, Span, 31.f, Fade(Bright, Up), 1.18f, FP::Medium, 3)+14.f;
			Down += Wrapped(Paint, Calm(Detail.Body), L, Down, Span, 19.f, Fade(Plain, .80f*Up), 1.44f, FP::Regular, 7)+22.f;
			for (const FSpaceMenuStat& Stat : Detail.Stats)
			{
				if (Down+48.f > BodyY+BodyH-12.f) { break; }
				Paint.Rect(L, Down, Span, 1.f, Fade(Hair, Up));
				Paint.Text(Sentence(Stat.Label), L, Down+13.f, 18.f, Fade(Quiet, 1.15f*Up));
				Paint.Text(Calm(Stat.Value), L+Span, Down+12.f, 19.f, Fade(Toned(Stat.Colour, Bright), Up), FP::Right, FP::Medium);
				if (Stat.Bar >= 0.0)
				{
					Meter(Paint, L, Down+43.f, Span, 4.f, Stat.Bar, Fade(Toned(Stat.Colour, Lit), Up));
					Down += 60.f;
				}
				else { Down += 47.f; }
			}
		}
		else if (Shown.Art)
		{
			Shown.Art(Paint, CX+24.f, BodyY+24.f, SideW-48.f, BodyH-48.f, Cursor());
		}
	}

	// --- the foot: what the row under the cursor is about, and the keys that work here.
	bool bActs = false;
	bool bSides = false;
	for (const FSpaceMenuRow& Row : Shown.Rows)
	{
		bActs = bActs || Row.Act;
		bSides = bSides || Row.ActLeft || Row.ActRight;
	}
	float KeyX = SX+SW;
	const auto KeyLeftOf = [&](const TCHAR* Legend, const FString& Words)
	{
		// (Measured as SpaceHudArt::Cap and Key draw it.)
		const float Type = 25.f*(FCString::Strlen(Legend) > 1 ? .58f : .70f);
		KeyX -= FMath::Max(25.f, Paint.Measure(Legend, Type, FP::Bold)+14.f)+9.f+Paint.Measure(Sentence(Words), 18.f, FP::Medium);
		Key(Paint, Legend, Words, KeyX, FootY, .92f*Up);
		KeyX -= 30.f;
	};
	KeyLeftOf(UsingPad() ? TEXT("B") : TEXT("Esc"), Stack.Num() > 1 ? TEXT("back") : TEXT("close"));
	if (bSides || Shown.bTwoPane)
	{
		KeyLeftOf(TEXT("← →"), !Shown.SideKeys.IsEmpty() ? Shown.SideKeys : Shown.bTwoPane ? FString(TEXT("other side")) : FString(TEXT("less / more")));
	}
	if (bActs)
	{
		KeyLeftOf(UsingPad() ? TEXT("A") : TEXT("Enter"), TEXT("choose"));
	}
	// What came of the last choice stands where the hint was, for a moment.
	bool bTold = false;
	if (const FString Told = SpaceLog::Told(); !Told.IsEmpty()) { Hint = Told; bTold = true; }
	Paint.Text(Fitted(Paint, Sentence(Hint), 19.f, KeyX-SX-30.f), SX, FootY+3.f, 19.f, Fade(bTold ? Amber : Quiet, 1.2f*Up));
}
