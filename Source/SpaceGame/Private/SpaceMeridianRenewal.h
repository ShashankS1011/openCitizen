#pragma once

#include "SpacePlaceLayer.h"

namespace SpaceMeridianRenewal
{
	// The signed parent and layout have already been checked by Assemble.
	// A disabled layer never changes the original numbered address tape.
	using SpacePlaceLayer::FDoc;
	using SpacePlaceLayer::FRows;

	inline bool Index(const TSharedPtr<FJsonValue>& V, int32& Value)
	{
		return V && V->Type == EJson::Number && V->TryGetNumber(Value)
			&& Value >= 0 && V->AsNumber() == double(Value);
	}

	inline bool Stage(const FDoc& Plan, int32 Level, const FRows& Ids, FRows& Instances)
	{
		if (!Plan || Level < 0 || Level > 3) { return false; }
		if (!Level || !Plan->HasField(TEXT("renewal"))) { return true; }
		const FDoc* Doc = nullptr;
		if (!Plan->TryGetObjectField(TEXT("renewal"),Doc) || !*Doc) { return false; }
		const FDoc& Data = *Doc;
		FString Schema, Basis;
		int32 First = 0, BaseCount = 0;
		if (!Data->TryGetStringField(TEXT("schema"),Schema) || Schema != TEXT("meridian_renewal_v1")
			|| !Data->TryGetStringField(TEXT("basis"),Basis) || Basis.Len() != 64
			|| !Data->TryGetNumberField(TEXT("first_level"),First) || First < 1 || First > 3
			|| Data->GetNumberField(TEXT("first_level")) != double(First)
			|| !Data->TryGetNumberField(TEXT("base_count"),BaseCount) || BaseCount > Instances.Num()
			|| Data->GetNumberField(TEXT("base_count")) != double(BaseCount))
		{
			return false;
		}
		if (Level < First) { return true; }
		// These bounds belong only to the pinned NEXT v9 source tape.
		constexpr int32 FirstShell = 33;
		constexpr int32 EndShell = FirstShell + 11199;
		constexpr int32 OriginalRows = 61957;
		const FRows *Groups = nullptr, *Sockets = nullptr, *Poses = nullptr;
		if (BaseCount != OriginalRows || !Data->TryGetArrayField(TEXT("groups"),Groups) || Groups->IsEmpty()
			|| !Data->TryGetArrayField(TEXT("sockets"),Sockets)
			|| !Data->TryGetArrayField(TEXT("rows"),Poses) || Poses->IsEmpty()) { return false; }

		TSet<int32> Selected;
		int32 LastBlock = INDEX_NONE;
		for (const auto& Entry : *Groups)
		{
			const FRows* Group = nullptr;
			int32 Block = INDEX_NONE;
			if (!Entry || !Entry->TryGetArray(Group) || Group->Num() < 2
				|| !Index((*Group)[0],Block) || Block <= LastBlock) { return false; }
			LastBlock = Block;
			for (int32 J = 1; J < Group->Num(); ++J)
			{
				int32 Address = INDEX_NONE;
				if (!Index((*Group)[J],Address) || Address < FirstShell || Address >= EndShell
					|| Selected.Contains(Address)) { return false; }
				Selected.Add(Address);
			}
		}
		// An overhead fixture depends on both supports. Withdrawing either
		// takes the fixture, never the other host or the entire part family.
		for (const auto& Entry : *Sockets)
		{
			const FRows* Mount = nullptr;
			int32 Address = INDEX_NONE;
			if (!Entry || !Entry->TryGetArray(Mount) || Mount->Num() < 2 || Mount->Num() > 3
				|| !Index((*Mount)[0],Address) || Address < EndShell || Address >= BaseCount
				|| Selected.Contains(Address)) { return false; }
			bool Attached = false;
			for (int32 J = 1; J < Mount->Num(); ++J)
			{
				int32 Host = INDEX_NONE;
				if (!Index((*Mount)[J],Host) || Host < FirstShell || Host >= EndShell) { return false; }
				Attached |= Selected.Contains(Host);
			}
			if (!Attached) { return false; }
			Selected.Add(Address);
		}

		// Every compact record names the absolute address, expected model
		// and the original six numbers, including the palette. Refuse a
		// previously replaced, moved or otherwise revised address.
		if (Poses->Num() != Selected.Num()) { return false; }
		int32 Last = INDEX_NONE;
		for (const auto& Entry : *Poses)
		{
			const FRows *Pose = nullptr, *Current = nullptr;
			int32 Address = INDEX_NONE, Kind = INDEX_NONE;
			FString Name;
			if (!Entry || !Entry->TryGetArray(Pose) || Pose->Num() != 8
				|| !Index((*Pose)[0],Address) || Address <= Last || !Selected.Contains(Address)
				|| !(*Pose)[1] || !(*Pose)[1]->TryGetString(Name)
				|| !Index((*Pose)[2],Kind) || !Ids.IsValidIndex(Kind) || !Ids[Kind] || Ids[Kind]->AsString() != Name
				|| !Instances[Address] || !Instances[Address]->TryGetArray(Current)
				|| !SpacePlaceLayer::Numbers(Current,6)) { return false; }
			Last = Address;
			for (int32 J = 0; J < 6; ++J)
			{
				const auto& Value = (*Pose)[J+2];
				if (!Value || Value->Type != EJson::Number || Value->AsNumber() != (*Current)[J]->AsNumber())
				{
					return false;
				}
			}
		}
		// The caller owns this private copy. Replace the array item itself
		// rather than resetting shared FJsonValue contents in the report.
		for (int32 Address : Selected)
		{
			Instances[Address] = MakeShared<FJsonValueArray>(FRows{});
		}
		return true;
	}
}

