#include "SpaceMenu.h"

#include "SpacePaint.h"
#include "SpaceUi.h"

namespace
{
	using namespace SpaceUi;

	constexpr float RowH = 44.f;
	constexpr float HeadH = 38.f;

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
			Paint.Rect(X, Top, ListW, Base-Top, Fade(FLinearColor(.003f,.013f,.021f,.94f), Up));
			Paint.Rect(X, Top, 3.f, 59.f, Fade(Amber, Up));
			Label(Paint, TEXT("Earlier"), L, Top+20.f, 17.f, Fade(Amber, Up));
			Paint.Text(FString::Printf(TEXT("%02d  /  %02d"), ReadingAt+1, Exchanges()-1),
				X+ListW-27.f, Top+20.f, 17.f, Fade(Glass, Up), FP::Right, FP::Mono);
			Paint.Rect(L, Top+59.f, Span, 1.f, Fade(Glass, .32f*Up));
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
			const FLinearColor Fill = bHot ? FLinearColor(0.028f, 0.105f, 0.135f, 0.98f) : FLinearColor(0.004f, 0.012f, 0.020f, 0.81f);
			Paint.Rect(X, Y, ListW, Height, Fade(Fill, Up));
			if (bHot) { Paint.Rect(X, Y, 4.f, Height, Fade(Amber, Up)); }
			const float Centre = Y + Height * 0.5f;
			const FString Legend = UsingPad() ? FString(bHot ? TEXT("A") : TEXT("")) : I < 10 ? FString::FromInt((I + 1) % 10) : FString();
			Paint.Text(Legend, X + 31.f, Centre - 11.f, 19.f,
				Fade(bHot ? Amber : Glass, Up), FP::Centre, FP::Mono);
			const float TagW = Row.Right.IsEmpty() ? 0.f : Paint.Measure(Row.Right, 17.f, FP::Mono) + 20.f;
			Paint.Text(Fitted(Paint, Row.Left, 21.f, ListW - 82.f - TagW), X + 55.f, Centre - 13.f, 21.f, Fade(Ink, Up));
			Paint.Text(Row.Right, X + ListW - 19.f, Centre - 10.f, 17.f, Fade(bHot ? Amber : Glass, Up), FP::Right, FP::Mono);
			RowBoxes.Emplace(FBox2D(FVector2D(X, Y), FVector2D(X + ListW, Y + Height)), I);
		}
		Command(EConversationKey::Reply, UsingPad() ? TEXT("A") : TEXT("F"), TEXT("Reply"));
		if (Shown.Replay) { Command(EConversationKey::Repeat, UsingPad() ? TEXT("X") : TEXT("R"), TEXT("Repeat")); }
		if (Exchanges() > 1) { Command(EConversationKey::History, UsingPad() ? TEXT("Y") : TEXT("H"), TEXT("History")); }
		Command(EConversationKey::Leave, UsingPad() ? TEXT("B") : TEXT("Esc"), TEXT("Leave"));
		return;
	}

	// The view behind goes dark, more so toward the edges.
	Paint.Rect(0.f, 0.f, W, H, FLinearColor(0.f, 0.008f, 0.014f, 0.62f * Up));
	Gradient(Paint, 0.f, 0.f, W, 150.f, FLinearColor(0.f, 0.f, 0.f, 0.5f * Up), FLinearColor(0.f, 0.f, 0.f, 0.f));
	Gradient(Paint, 0.f, H - 150.f, W, 150.f, FLinearColor(0.f, 0.f, 0.f, 0.f), FLinearColor(0.f, 0.f, 0.f, 0.5f * Up));

	const float SW = FMath::Min(W - 80.f, 1780.f);
	const float SX = (W - SW) * 0.5f;
	const float SY = 52.f + (1.f - Up) * 18.f;
	const float SH = H - 104.f;
	Panel(Paint, SX, SY, SW, SH, 26.f, Accent, Up);

	// --- the head: a picture, the title, and how the pilot's books stand.
	Paint.Rect(SX + 26.f, SY + 22.f, 5.f, 70.f, Fade(Accent, Up));
	float TitleX = SX + 50.f;
	if (!Shown.Glyph.IsEmpty())
	{
		Glyph(Paint, Shown.Glyph, TitleX, SY + 24.f, 64.f, Fade(Accent, Up), 2.2f);
		TitleX += 84.f;
	}
	// The status, at the right: each part in a box of its own.
	TArray<FString> Chips;
	Shown.Status.ParseIntoArray(Chips, TEXT("    "));
	float ChipX = SX + SW - 34.f;
	for (int32 Index = Chips.Num() - 1; Index >= 0; --Index)
	{
		const FString Words = Chips[Index].TrimStartAndEnd();
		const float Wide = Paint.Measure(Words, 24.f, FP::Mono) + 36.f;
		ChipX -= Wide;
		Paint.Rect(ChipX, SY + 30.f, Wide, 46.f, Fade(Amber, 0.07f * Up));
		Paint.Frame(ChipX, SY + 30.f, Wide, 46.f, Fade(Amber, 0.34f * Up), 1.f);
		Paint.Text(Words, ChipX + 18.f, SY + 39.f, 24.f, Fade(Amber, Up), FP::Left, FP::Mono);
		ChipX -= 12.f;
	}
	const float TitleWide = ChipX - TitleX - 20.f;
	Paint.Text(Fitted(Paint, Shown.Title.ToUpper(), 40.f, TitleWide, FP::Bold), TitleX, SY + 18.f, 40.f, Fade(Ink, Up), FP::Left, FP::Bold, 60);
	Paint.Text(Fitted(Paint, Shown.Subtitle, 20.f, SW - (TitleX - SX) - 50.f), TitleX + 2.f, SY + 70.f, 20.f, Fade(InkDim, Up));
	Gradient(Paint, SX + 26.f, SY + 108.f, SW - 52.f, 1.5f, Fade(Accent, 0.55f * Up), Fade(Accent, 0.05f * Up), true);

	// --- tabs.
	float BodyY = SY + 124.f;
	if (Shown.Tabs.Num() > 0)
	{
		float TabX = SX + 30.f;
		TabX += Key(Paint, UsingPad() ? TEXT("LB") : TEXT("Q"), TEXT(""), TabX, BodyY + 6.f, 0.8f * Up) + 6.f;
		for (int32 Index = 0; Index < Shown.Tabs.Num(); ++Index)
		{
			const bool bOn = Index == Shown.Tab;
			const float Wide = Paint.Measure(Shown.Tabs[Index].ToUpper(), 20.f, FP::Bold, 120) + 44.f;
			if (bOn)
			{
				Gradient(Paint, TabX, BodyY, Wide, 40.f, Fade(Accent, 0.04f * Up), Fade(Accent, 0.24f * Up));
				Paint.Rect(TabX, BodyY + 38.f, Wide, 3.f, Fade(Accent, Up));
			}
			else
			{
				Paint.Rect(TabX, BodyY + 40.f, Wide, 1.f, Fade(Accent, 0.25f * Up));
			}
			Paint.Text(Shown.Tabs[Index].ToUpper(), TabX + Wide * 0.5f, BodyY + 8.f, 20.f, Fade(bOn ? Ink : InkDim, Up), FP::Centre, FP::Bold, 120);
			TabBoxes.Add(TPair<FBox2D, int32>(FBox2D(FVector2D(TabX, BodyY), FVector2D(TabX + Wide, BodyY + 42.f)), Index));
			TabX += Wide + 4.f;
		}
		Key(Paint, UsingPad() ? TEXT("RB") : TEXT("E"), TEXT(""), TabX + 6.f, BodyY + 6.f, 0.8f * Up);
		BodyY += 60.f;
	}

	const float FootY = SY + SH - 70.f;
	const float BodyH = FootY - BodyY - 12.f;
	const bool bCard = Shown.Rows.IsValidIndex(Cursor()) && Shown.Rows[Cursor()].Detail.IsSet();
	bool bAnyCard = false;
	bool bAnyGlyph = false;
	for (const FSpaceMenuRow& Row : Shown.Rows)
	{
		bAnyCard = bAnyCard || Row.Detail.IsSet();
		bAnyGlyph = bAnyGlyph || !Row.Glyph.IsEmpty();
	}
	const float SideW = (Shown.Art || bAnyCard) ? FMath::Min(620.f, SW * 0.36f) : 0.f;
	const float ListX = SX + 28.f;
	const float ListW = SW - 56.f - (SideW > 0.f ? SideW + 24.f : 0.f);

	// --- the rows, in one pane or two.
	const int32 Panes = Shown.bTwoPane ? 2 : 1;
	const float PaneW = Shown.bTwoPane ? (ListW - 22.f) * 0.5f : ListW;
	FString Hint;
	for (int32 Pane = 0; Pane < Panes; ++Pane)
	{
		const float PX = ListX + Pane * (PaneW + 22.f);
		float PY = BodyY;
		float PH = BodyH;
		if (Shown.bTwoPane)
		{
			Card(Paint, PX, PY, PaneW, PH, Fade(Accent, 0.7f), In * Up);
			Label(Paint, Shown.PaneTitles[Pane], PX + 18.f, PY + 12.f, 18.f, Fade(Ink, Up));
			Paint.Text(Shown.PaneNotes[Pane], PX + PaneW - 16.f, PY + 11.f, 18.f, Fade(Amber, Up), FP::Right, FP::Mono);
			Paint.Rect(PX + 12.f, PY + 42.f, PaneW - 24.f, 1.f, Fade(Accent, 0.3f * Up));
			PY += 50.f;
			PH -= 56.f;
		}
		// How tall the pane's rows are in all, and where the cursor's row falls, for scrolling.
		float Tall = 0.f;
		float CursorTop = -1.f;
		for (int32 Index = 0; Index < Shown.Rows.Num(); ++Index)
		{
			const FSpaceMenuRow& Row = Shown.Rows[Index];
			if (Shown.bTwoPane && Row.Column != Pane)
			{
				continue;
			}
			if (Index == Cursor())
			{
				CursorTop = Tall;
			}
			Tall += Row.bHeading ? HeadH : RowH;
		}
		float& Scrolled = Scroll[Pane];
		if (CursorTop >= 0.f)
		{
			Scrolled = FMath::Clamp(Scrolled, CursorTop + RowH * 2.f - PH, FMath::Max(CursorTop - RowH, 0.f));
		}
		Scrolled = FMath::Clamp(Scrolled, 0.f, FMath::Max(Tall - PH, 0.f));
		const float LeftPad = bAnyGlyph ? 60.f : 20.f;
		const float MidX = PX + (Shown.bTwoPane ? PaneW * 0.62f : PaneW * 0.66f);
		float Y = PY - Scrolled;
		int32 Drawn = 0;
		for (int32 Index = 0; Index < Shown.Rows.Num(); ++Index)
		{
			const FSpaceMenuRow& Row = Shown.Rows[Index];
			if (Shown.bTwoPane && Row.Column != Pane)
			{
				continue;
			}
			const float High = Row.bHeading ? HeadH : RowH;
			const float Top = Y;
			Y += High;
			if (Top < PY - 1.f || Top + High > PY + PH + 1.f)
			{
				continue;
			}
			// Rows come in one after another when a page opens.
			const float Seen = Up * FMath::Clamp(static_cast<float>((Time - PageAt - 0.012 * Drawn) / 0.14), 0.f, 1.f);
			++Drawn;
			if (Row.bHeading)
			{
				Label(Paint, Row.Left, PX + 18.f, Top + 14.f, 15.f, Fade(Accent, 0.75f * Seen));
				if (!Shown.bTwoPane)
				{
					Label(Paint, Row.Mid, MidX, Top + 14.f, 15.f, Fade(Accent, 0.75f * Seen), FP::Right);
				}
				Label(Paint, Row.Right, PX + PaneW - 18.f, Top + 14.f, 15.f, Fade(Accent, 0.75f * Seen), FP::Right);
				Paint.Rect(PX + 12.f, Top + High - 3.f, PaneW - 24.f, 1.f, Fade(Accent, 0.22f * Seen));
				continue;
			}
			const bool bOn = Index == Cursor();
			const bool bCan = Row.CanChoose();
			if (bOn)
			{
				const float Pulse = 0.85f + 0.15f * FMath::Sin(static_cast<float>(Time) * 4.2f);
				Gradient(Paint, PX + 6.f, Top + 1.f, PaneW - 12.f, High - 3.f, Fade(Accent, 0.30f * Pulse * Seen), Fade(Accent, 0.05f * Seen), true);
				Paint.Rect(PX + 6.f, Top + 1.f, 4.f, High - 3.f, Fade(Accent, Seen));
				Paint.Line(PX + 6.f, Top + 1.f, PX + PaneW - 6.f, Top + 1.f, Fade(Accent, 0.4f * Seen), 1.f);
				Paint.Line(PX + 6.f, Top + High - 2.f, PX + PaneW - 6.f, Top + High - 2.f, Fade(Accent, 0.4f * Seen), 1.f);
				Hint = Row.Hint;
			}
			RowBoxes.Add(TPair<FBox2D, int32>(FBox2D(FVector2D(PX, Top), FVector2D(PX + PaneW, Top + High)), Index));
			const FLinearColor Colour = Fade(bCan ? Row.Colour : Fade(Row.Colour, 0.6f), Seen);
			if (!Row.Glyph.IsEmpty())
			{
				Glyph(Paint, Row.Glyph, PX + 22.f, Top + 8.f, 27.f, Fade(bOn ? Ink : Colour, Seen));
			}
			const float RightWide = Row.Right.IsEmpty() ? 0.f : Paint.Measure(Row.Right, 22.f, FP::Mono);
			const float MidWide = Row.Mid.IsEmpty() || Shown.bTwoPane ? 0.f : Paint.Measure(Row.Mid, 21.f, FP::Mono);
			const float LeftRoom = (Shown.bTwoPane ? PX + PaneW - 28.f - RightWide : MidX - MidWide) - (PX + LeftPad) - 18.f;
			Paint.Text(Fitted(Paint, Row.Left, 25.f, LeftRoom, bOn ? FP::Bold : FP::Regular), PX + LeftPad, Top + 6.f, 25.f, bOn ? Fade(Ink, Seen) : Colour, FP::Left, bOn ? FP::Bold : FP::Regular);
			if (!Shown.bTwoPane)
			{
				const float MidRoom = MidX - (PX + LeftPad) - 40.f;
				Paint.Text(Fitted(Paint, Row.Mid, 21.f, MidRoom, FP::Mono), MidX, Top + 9.f, 21.f, Fade(Colour, 0.86f), FP::Right, FP::Mono);
			}
			Paint.Text(Row.Right, PX + PaneW - 20.f, Top + 9.f, 22.f, Colour, FP::Right, FP::Mono);
			if (Row.Meter >= 0.0)
			{
				Meter(Paint, PX + PaneW - 20.f - 120.f, Top + High - 8.f, 120.f, 3.f, Row.Meter, Fade(Row.MeterColour, Seen), 12);
			}
		}
		// More above or below than fits: a thin bar at the side says where.
		if (Tall > PH + 1.f)
		{
			const float Track = PH - 8.f;
			Paint.Rect(PX + PaneW - 4.f, PY + 4.f, 2.f, Track, Fade(Accent, 0.14f * Up));
			Paint.Rect(PX + PaneW - 5.f, PY + 4.f + Track * Scrolled / Tall, 4.f, Track * PH / Tall, Fade(Accent, 0.7f * Up));
		}
	}

	// --- beside the list: the page's own drawing, or the card of whatever the cursor is on.
	if (SideW > 0.f)
	{
		const float CX = SX + SW - 28.f - SideW;
		Card(Paint, CX, BodyY, SideW, BodyH, Accent, Up);
		if (bCard)
		{
			const FSpaceMenuDetail& Detail = Shown.Rows[Cursor()].Detail;
			const FLinearColor Tone = Detail.Accent;
			// The picture, on a faint grid.
			const float Box = 150.f;
			Paint.Rect(CX + 24.f, BodyY + 24.f, Box, Box, Fade(Tone, 0.06f * Up));
			for (int32 Line = 1; Line < 5; ++Line)
			{
				Paint.Rect(CX + 24.f + Box * Line / 5.f, BodyY + 24.f, 1.f, Box, Fade(Tone, 0.09f * Up));
				Paint.Rect(CX + 24.f, BodyY + 24.f + Box * Line / 5.f, Box, 1.f, Fade(Tone, 0.09f * Up));
			}
			Paint.Frame(CX + 24.f, BodyY + 24.f, Box, Box, Fade(Tone, 0.45f * Up), 1.2f);
			Glyph(Paint, Detail.Glyph.IsEmpty() ? FString(TEXT("box")) : Detail.Glyph, CX + 24.f + 27.f, BodyY + 24.f + 27.f, Box - 54.f, Fade(Tone, Up), 3.f);
			const float TextX = CX + 24.f + Box + 22.f;
			const float TextW = SideW - Box - 70.f;
			Label(Paint, Detail.Kind, TextX, BodyY + 26.f, 15.f, Fade(Tone, 0.9f * Up));
			const float TitleDown = Wrapped(Paint, Detail.Title, TextX, BodyY + 50.f, TextW, 30.f, Fade(Ink, Up), 1.16f, FP::Bold, 3);
			float Down = FMath::Max(BodyY + 24.f + Box + 20.f, BodyY + 50.f + TitleDown + 12.f);
			Down += Wrapped(Paint, Detail.Body, CX + 26.f, Down, SideW - 52.f, 20.f, Fade(InkDim, Up), 1.36f, FP::Regular, 7) + 16.f;
			for (const FSpaceMenuStat& Stat : Detail.Stats)
			{
				if (Down + 44.f > BodyY + BodyH - 8.f)
				{
					break;
				}
				Label(Paint, Stat.Label, CX + 26.f, Down + 4.f, 15.f, Fade(InkDim, Up));
				Paint.Text(Stat.Value, CX + SideW - 26.f, Down - 1.f, 21.f, Fade(Stat.Colour, Up), FP::Right, FP::Mono);
				if (Stat.Bar >= 0.0)
				{
					Meter(Paint, CX + 26.f, Down + 29.f, SideW - 52.f, 5.f, Stat.Bar, Fade(Stat.Colour, Up), 24);
					Down += 46.f;
				}
				else
				{
					Paint.Rect(CX + 26.f, Down + 30.f, SideW - 52.f, 1.f, Fade(Accent, 0.14f * Up));
					Down += 40.f;
				}
			}
		}
		else if (Shown.Art)
		{
			Shown.Art(Paint, CX + 14.f, BodyY + 14.f, SideW - 28.f, BodyH - 28.f, Cursor());
		}
	}

	// --- the foot: what the row under the cursor is about, and the keys that work here.
	Paint.Rect(SX + 26.f, FootY, SW - 52.f, 1.f, Fade(Accent, 0.25f * Up));
	bool bActs = false;
	bool bSides = false;
	for (const FSpaceMenuRow& Row : Shown.Rows)
	{
		bActs = bActs || Row.Act;
		bSides = bSides || Row.ActLeft || Row.ActRight;
	}
	float KeyX = SX + SW - 34.f;
	const auto KeyLeftOf = [&](const TCHAR* Legend, const FString& Words)
	{
		const float Wide = FMath::Max(Paint.Measure(Legend, 17.f, FP::Bold) + 16.f, 30.f) + 9.f + Paint.Measure(Words, 19.f);
		KeyX -= Wide;
		Key(Paint, Legend, Words, KeyX, FootY + 20.f, Up);
		KeyX -= 26.f;
	};
	KeyLeftOf(UsingPad() ? TEXT("B") : TEXT("Esc"), Stack.Num() > 1 ? TEXT("back") : TEXT("close"));
	if (Shown.Tabs.Num() > 1)
	{
		KeyLeftOf(UsingPad() ? TEXT("LB RB") : TEXT("Q E"), TEXT("tabs"));
	}
	if (bSides || Shown.bTwoPane)
	{
		KeyLeftOf(TEXT("← →"), !Shown.SideKeys.IsEmpty() ? Shown.SideKeys : Shown.bTwoPane ? FString(TEXT("other side")) : FString(TEXT("less / more")));
	}
	if (bActs)
	{
		KeyLeftOf(UsingPad() ? TEXT("A") : TEXT("Enter"), TEXT("choose"));
	}
	KeyLeftOf(TEXT("↑ ↓"), TEXT("move"));
	Paint.Text(Fitted(Paint, Hint, 21.f, KeyX - SX - 60.f), SX + 34.f, FootY + 22.f, 21.f, Fade(Amber, Up));
}
