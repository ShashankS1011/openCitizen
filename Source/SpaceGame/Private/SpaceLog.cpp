#include "SpaceLog.h"

#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformTime.h"
#include "InputCoreTypes.h"
#include "SpaceCharacter.h"
#include "SpaceFactions.h"
#include "SpaceGameMode.h"
#include "SpaceMenu.h"
#include "SpaceShip.h"
#include "SpaceShipSystems.h"
#include "SpaceSystem.h"
#include "SpaceUi.h"

namespace
{
	struct FLine
	{
		FString Words;
		int32 Day = 0;
		double At = 0.;
		int32 Times = 1;
	};

	struct FBook
	{
		TWeakObjectPtr<const UWorld> World;
		TArray<FLine> Lines;
		FString Answer;
		double AnswerAt = -100., ActedAt = -100.;
		FString Told;
		double ToldAt = -100.;
	};

	constexpr int32 Kept = 120;
	constexpr double AnswerFor = 2.4, AnswerFade = .45;

	FBook& Book(const UWorld* World)
	{
		static FBook Now;
		if (World && Now.World.Get() != World) { Now = FBook(); Now.World = World; }
		return Now;
	}

	bool Shouted(const FString& Word)
	{
		int32 Letters = 0;
		for (const TCHAR C : Word)
		{
			if (FChar::IsAlpha(C)) { ++Letters; if (FChar::ToUpper(C) != C) { return false; } }
		}
		return Letters > 1 || (Letters == 1 && Word.Len() == 1);
	}
}

FString SpaceLog::Sentence(const FString& Words, const ASpaceGameMode* Game)
{
	// Leave alone what is already written as a sentence.
	int32 Small = 0, Capital = 0;
	for (const TCHAR C : Words)
	{
		if (FChar::IsAlpha(C)) { FChar::IsUpper(C) ? ++Capital : ++Small; }
	}
	if (Capital <= Small) { return Words; }
	FString Out;
	FString Word;
	bool bFirst = true;
	const auto Close = [&]()
	{
		if (Word.IsEmpty()) { return; }
		if (Shouted(Word))
		{
			Word = Word.ToLower();
			if (Word == TEXT("i")) { Word = TEXT("I"); }
			if (bFirst) { Word[0] = FChar::ToUpper(Word[0]); }
		}
		bFirst = false;
		Out += Word;
		Word.Reset();
	};
	for (const TCHAR C : Words)
	{
		if (FChar::IsAlpha(C) || C == TEXT('\'') || C == TCHAR(0x2019)) { Word += C; continue; }
		Close();
		Out += C;
		if (C == TEXT('.') || C == TEXT('!') || C == TEXT('?') || C == TEXT('"') || C == TCHAR(0x00B7)) { bFirst = true; }
	}
	Close();
	if (Game)
	{
		TArray<FString> Names;
		for (int32 I = 0; I < Game->Places().Num(); ++I) { Names.Add(Game->Places().Place(I).Name); }
		for (int32 I = 0; I < static_cast<int32>(ESpaceFaction::Count); ++I)
		{
			Names.Add(FSpaceFactions::Info(static_cast<ESpaceFaction>(I)).Name);
			Names.Add(FSpaceFactions::Info(static_cast<ESpaceFaction>(I)).Short);
		}
		for (const FSpaceShipClass& Kind : SpaceShips::Classes()) { Names.Add(Kind.Name); }
		Names.Sort([](const FString& A, const FString& B) { return A.Len() < B.Len(); });
		for (const FString& Name : Names)
		{
			if (Name.Len() < 3) { continue; }
			// Whole words only, so that a short name does not turn up inside another word.
			for (int32 From = 0, At; (At = Out.Find(Name, ESearchCase::IgnoreCase, ESearchDir::FromStart, From)) != INDEX_NONE; From = At+Name.Len())
			{
				const bool bBefore = At == 0 || !FChar::IsAlpha(Out[At-1]), bAfter = At+Name.Len() >= Out.Len() || !FChar::IsAlpha(Out[At+Name.Len()]);
				if (bBefore && bAfter) { for (int32 I = 0; I < Name.Len(); ++I) { Out[At+I] = Name[I]; } }
			}
		}
	}
	return Out;
}

void SpaceLog::Acted(const UWorld& World) { Book(&World).ActedAt = FPlatformTime::Seconds(); }

void SpaceLog::Note(const ASpaceGameMode& Game, const FString& Words)
{
	const UWorld* World = Game.GetWorld();
	if (Words.IsEmpty() || !World) { return; }
	// Several things told in one breath are several lines.
	TArray<FString> Parts;
	if (Words.ParseIntoArray(Parts, TEXT("  ·  ")) > 1)
	{
		for (const FString& Each : Parts) { Note(Game, Each.TrimStartAndEnd()); }
		return;
	}
	FBook& Now = Book(World);
	const FString Line = Sentence(Words, &Game);
	const double Real = FPlatformTime::Seconds();
	if (!Now.Lines.IsEmpty() && Now.Lines.Last().Words == Line) { ++Now.Lines.Last().Times; Now.Lines.Last().At = World->GetTimeSeconds(); }
	else
	{
		FLine& Added = Now.Lines.AddDefaulted_GetRef();
		Added.Words = Line;
		Added.Day = Game.Books().Day();
		Added.At = World->GetTimeSeconds();
		if (Now.Lines.Num() > Kept) { Now.Lines.RemoveAt(0, Now.Lines.Num()-Kept); }
	}
	if (Game.Menu().IsOpen())
	{
		Now.Told = Line;
		Now.ToldAt = Real;
		return;
	}
	// An answer to the hand: something was pressed in this frame or the last few.
	bool bAsked = Real-Now.ActedAt < .3;
	if (const APlayerController* Player = World->GetFirstPlayerController())
	{
		for (const FKey& Key : {EKeys::F, EKeys::E, EKeys::Enter, EKeys::R, EKeys::Four, EKeys::Five, EKeys::K, EKeys::H, EKeys::T, EKeys::LeftMouseButton, EKeys::Gamepad_FaceButton_Bottom})
		{
			bAsked |= Player->WasInputKeyJustPressed(Key);
		}
	}
	if (bAsked)
	{
		Now.Answer = Line;
		Now.AnswerAt = Real;
	}
}

void SpaceLog::Alarm(ASpaceGameMode& Game, const FString& Words)
{
	Game.Announce(Words);
	ASpaceCharacter* Walker = Game.PlayerCharacter();
	const ASpaceShip* Ship = Game.PlayerShip();
	if (Walker && Ship && (Walker->IsAboard() || Ship->HasPilot()))
	{
		Walker->Hear(Ship->Class().Name, Sentence(Words, &Game));
	}
}

FString SpaceLog::Answer(double& OutFresh)
{
	const FBook& Now = Book(nullptr);
	const double Age = FPlatformTime::Seconds()-Now.AnswerAt;
	OutFresh = FMath::Clamp(FMath::Min(Age/.12, (AnswerFor-Age)/AnswerFade), 0., 1.);
	return Now.Answer;
}

FString SpaceLog::Told()
{
	const FBook& Now = Book(nullptr);
	return FPlatformTime::Seconds()-Now.ToldAt < 4. ? Now.Told : FString();
}

int32 SpaceLog::Num() { return Book(nullptr).Lines.Num(); }

void SpaceLog::Page(FSpaceMenuPage& Page, const ASpaceGameMode& Game)
{
	using namespace SpaceUi;
	Page.Glyph = TEXT("board");
	Page.Subtitle = TEXT("What has happened, latest first.");
	const FBook& Now = Book(Game.GetWorld());
	const double Time = Game.GetWorld()->GetTimeSeconds();
	int32 Day = INDEX_NONE;
	for (int32 I = Now.Lines.Num()-1; I >= 0; --I)
	{
		const FLine& Line = Now.Lines[I];
		if (Line.Day != Day)
		{
			Day = Line.Day;
			Page.Heading(FString::Printf(TEXT("day %d"), Day));
		}
		const double Ago = Time-Line.At;
		FSpaceMenuRow& Row = Page.Add(Line.Times > 1 ? FString::Printf(TEXT("%s  (%d times)"), *Line.Words, Line.Times) : Line.Words, FString(),
			Ago < 60. ? FString(TEXT("just now")) : Ago < 3600. ? FString::Printf(TEXT("%.0f min ago"), FMath::FloorToDouble(Ago/60.)) : FString::Printf(TEXT("%.0f h ago"), FMath::FloorToDouble(Ago/3600.)));
		Row.Colour = Ago < 120. ? Ink : InkDim;
		Row.Hint = Line.Words;
	}
	if (Now.Lines.IsEmpty()) { Page.Add(TEXT("Nothing yet.")).Colour = InkDim; }
}
