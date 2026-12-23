#pragma once

#include "CoreMinimal.h"

/**
 * Why nobody did a thing. Each decision of the fighting mind that says no tells what stood in the way, first thing first, with the number it went by.
 * Only the free take listens (SpaceActTake.cpp); nothing in the game ever asks it, and it changes no decision.
 */
namespace SpaceFightWhy
{
	struct FNo { int32 Times = 0; double Least = 1.e9, Most = -1.e9, Sum = 0.; };
	struct FBook { bool bOn = false; TMap<FString, TMap<FString, FNo>> Acts; };
	inline FBook& Book() { static FBook One; return One; }

	struct FReason { bool bSo; const TCHAR* Words; double Value; };

	inline void Note(const TCHAR* Act, const TCHAR* Words, const double Value = 0.)
	{
		if (!Book().bOn) { return; }
		FNo& Each = Book().Acts.FindOrAdd(Act).FindOrAdd(Words);
		++Each.Times; Each.Sum += Value;
		Each.Least = FMath::Min(Each.Least, Value); Each.Most = FMath::Max(Each.Most, Value);
	}
	/** The first of these that is so. */
	inline void First(const TCHAR* Act, std::initializer_list<FReason> Reasons)
	{
		if (!Book().bOn) { return; }
		for (const FReason& Each : Reasons) { if (Each.bSo) { Note(Act, Each.Words, Each.Value); return; } }
		Note(Act, TEXT("by the roll of the dice"));
	}
}
