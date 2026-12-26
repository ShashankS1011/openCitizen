#pragma once

#include "CoreMinimal.h"
#include "Misc/SecureHash.h"

// Some places are fitted to one exact version of another file. If that file
// has changed they are left out, and the log has to say so where the test runs
// look for it: tools that read the log count every "[places] REFUSED" line.
namespace SpacePlaceSum
{
	inline bool Agrees(const TCHAR* Place, const FString& File, const FString& Wanted, const FString& Found)
	{
		if (Found.Equals(Wanted, ESearchCase::IgnoreCase)) { return true; }
		UE_LOG(LogTemp, Error, TEXT("[places] REFUSED %s: %s has changed since it was fitted (wanted %s, found %s). It is left out."),
			Place, *File, *Wanted, *Found);
		return false;
	}

	inline bool Same(const TCHAR* Place, const FString& File, const TArray<uint8>& Bytes, const FString& Wanted)
	{
		FSHAHash Sum;
		FSHA1::HashBuffer(Bytes.GetData(), Bytes.Num(), Sum.Hash);
		return Agrees(Place, File, Wanted, Sum.ToString());
	}
}
