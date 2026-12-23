#pragma once

#include "CoreMinimal.h"
#include "SpacePad.h"

struct FSpacePaint;

/** One figure on a detail card: a label, its value in words, and a bar if it has a share to show. */
struct FSpaceMenuStat
{
	FString Label;
	FString Value;
	double Bar = -1.0;  // 0 to 1, or less than 0 for none
	FLinearColor Colour = FLinearColor(0.42f, 0.95f, 1.f, 0.96f);
};

/** What is shown beside the list about the row the cursor is on: a picture, a name, a few lines and figures. */
struct FSpaceMenuDetail
{
	FString Title;
	FString Kind;   // a small label over the title: "SHIP COMPONENT", "RAIDER"
	FString Body;
	FString Glyph;  // see SpaceUi::Glyph
	FLinearColor Accent = FLinearColor(0.42f, 0.95f, 1.f, 0.96f);
	TArray<FSpaceMenuStat> Stats;

	bool IsSet() const { return !Title.IsEmpty(); }
	FSpaceMenuStat& Stat(const FString& Label, const FString& Value, const double Bar = -1.0)
	{
		FSpaceMenuStat& Each = Stats.AddDefaulted_GetRef();
		Each.Label = Label;
		Each.Value = Value;
		Each.Bar = Bar;
		return Each;
	}
};

/** One line of a menu page. With nothing to do when chosen it is only something to read. */
struct FSpaceMenuRow
{
	FString Left;
	FString Mid;
	FString Right;
	FLinearColor Colour = FLinearColor(0.42f, 0.95f, 1.f, 0.95f);
	bool bHeading = false;       // a small label over the rows that follow
	TFunction<void()> Act;       // Enter
	TFunction<void()> ActLeft;   // the left arrow (sell one, say)
	TFunction<void()> ActRight;  // the right arrow (buy one)
	FString Hint;                // shown at the foot while the cursor is on the row
	FString Glyph;               // a picture at the head of the row
	double Meter = -1.0;         // a small bar under the row's right-hand figures, 0 to 1; none below 0
	FLinearColor MeterColour = FLinearColor(0.42f, 0.95f, 1.f, 0.96f);
	int32 Column = 0;            // on a page of two panes: 0 the left pane, 1 the right
	FSpaceMenuDetail Detail;

	bool CanChoose() const { return !bHeading && (Act || ActLeft || ActRight || Detail.IsSet()); }
};

struct FSpaceMenuPage
{
	FString Title;
	FString Subtitle;
	FString SpokenLine; // Non-empty for a local, in-person conversation.
	bool bHandingOver = false;
	bool bIntroducing = false;
	TFunction<bool()> Replay;
	int32 CallRecipient = INDEX_NONE;
	FString Status;    // at the right of the title: money, room in the hold; parts set off by four spaces are drawn apart
	FString Keys;      // (no longer drawn; see SideKeys)
	FString SideKeys;  // what the left and right arrows do here: "sell / buy"
	FString Glyph;     // a picture at the head of the page
	FLinearColor Accent = FLinearColor(0.42f, 0.95f, 1.f, 0.96f);
	TArray<FSpaceMenuRow> Rows;

	/** Tabs across the top: the page's maker says which is open, and is told when another is asked for. */
	TArray<FString> Tabs;
	int32 Tab = 0;
	TFunction<void(int32)> OnTab;

	/** Two lists side by side (yours and theirs): rows say which with Column. */
	bool bTwoPane = false;
	FString PaneTitles[2];
	FString PaneNotes[2];

	/** Something drawn beside the list instead of a row's detail card: a ship's plan, a faction's ties. */
	TFunction<void(const FSpacePaint& Paint, float X, float Y, float W, float H, int32 Cursor)> Art;

	FSpaceMenuRow& Add(const FString& Left, const FString& Mid = FString(), const FString& Right = FString())
	{
		FSpaceMenuRow& Row = Rows.AddDefaulted_GetRef();
		Row.Left = Left;
		Row.Mid = Mid;
		Row.Right = Right;
		return Row;
	}
	FSpaceMenuRow& Heading(const FString& Left, const FString& Mid = FString(), const FString& Right = FString())
	{
		FSpaceMenuRow& Row = Add(Left, Mid, Right);
		Row.bHeading = true;
		return Row;
	}
};

/**
 * The game's one menu: a stack of pages over the view, for everything that is done by choosing
 * from a list (a market, a board of jobs, a shipyard's services, an inventory, hiring crew). A
 * page is a function that fills in its rows from the state of the game, and it is asked again
 * after every choice, so what is shown is always how things stand.
 *
 *   up, down     move          right, left   more, less (buy and sell); on two panes, the other pane
 *   Enter, F     choose        Q, E          the tab before, the tab after
 *   Esc, Tab     back; from the first page, close
 *   the mouse    points and chooses; the right button goes back; the wheel moves
 */
class SPACEGAME_API FSpaceMenu
{
public:
	using FBuilder = TFunction<void(FSpaceMenuPage&)>;

	bool IsOpen() const { return Stack.Num() > 0; }
	void Open(FBuilder Page);
	void Push(FBuilder Page);
	void Back();
	void Close();
	/** Builds the page again from how things stand now (after something changed it from outside). */
	void Refresh() { Rebuild(); }

	void Move(int32 Step);
	void Pick();
	bool PickResponse(int32 Index);
	bool RepeatReply() const;
	bool Reading() const { return Transcript.IsValidIndex(ReadingAt); }
	bool ToggleHistory();
	int32 Exchanges() const { return Transcript.Num(); }
	const FString& ReadingLine() const { return Reading() ? Transcript[ReadingAt].Reply : Shown.SpokenLine; }
	void Left();
	void Right();
	/** The tab before (-1) or after (1). */
	void StepTab(int32 Step);
	/** Opens the tab whose name starts with these words; false if there is none. */
	bool Tab(const FString& Starts);

	/** The mouse, in the layout's units: moved to a place, and pressed there. Pressed returns whether it landed on anything. */
	void Hover(const FVector2D& At);
	bool Press(const FVector2D& At);

	const FSpaceMenuPage& Page() const { return Shown; }
	int32 Cursor() const { return Cursors.IsEmpty() ? 0 : Cursors.Last(); }
	int32 Depth() const { return Stack.Num(); }
	/** Puts the cursor on the first row whose left-hand words start with these; false if there is none. For scripts. */
	bool Find(const FString& Starts);

	/** Sample before processing clicks or keys. The walker reads the
	 * same result later, even when a choice closed the page. */
	const SpacePad::FResult& ReadPad(const SpacePad::FInput& Input, double Seconds, bool bShuttleCard = false);
	const SpacePad::FResult* CurrentPad() const;
	void ApplyPad(SpacePad::EAction Action);
	bool UsingPad() const { return bPadHints; }
	void KeyboardHints() { bPadHints = false; }

	void Draw(const FSpacePaint& Paint, float W, float H) const;

private:
	void Rebuild();
	void Fresh();

	TArray<FBuilder> Stack;
	TArray<int32> Cursors;
	FSpaceMenuPage Shown;
	SpacePad::FReader Controller;
	SpacePad::FResult Pad;
	uint64 ReadAt = MAX_uint64;
	bool bPadHints = false;

	// Read-only text. Never retain an old menu action or an NPC reference here.
	struct FExchange { FString Prompt; FString Reply; };
	TArray<FExchange> Transcript;
	FString Prompt;
	int32 ReadingAt = INDEX_NONE;
	void ClearHistory();
	enum class EConversationKey : uint8 { Reply, Repeat, History, Earlier, Later, Leave };
	mutable TArray<TPair<FBox2D, EConversationKey>> ConversationKeys;

	// For the drawing: when the menu and the page came up, where the list has scrolled to, and
	// where each row and tab was last drawn (so the mouse can find them).
	double OpenedAt = 0.0;
	double PageAt = 0.0;
	mutable float Scroll[2] = {0.f, 0.f};
	mutable float Mark[2] = {-1.f, -1.f};   // where the light behind the chosen row is: it glides to the next one
	mutable double DrawnAt = 0.0;
	mutable TArray<TPair<FBox2D, int32>> RowBoxes;
	mutable TArray<TPair<FBox2D, int32>> TabBoxes;
};
