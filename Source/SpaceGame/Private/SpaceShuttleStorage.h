#pragma once

#include "Dom/JsonObject.h"
#include "SpaceShuttleRun.h"

namespace Starling::Storage
{
	inline constexpr const TCHAR* Field=TEXT("starling_first_cover_v1");

	inline int32 Read(const TSharedPtr<FJsonObject>& Root)
	{
		double Value=0.;
		if (Root && Root->HasTypedField<EJson::Number>(Field)) { Root->TryGetNumberField(Field,Value); }
		Cover Entry;
		Entry.Restore(Value);
		return Entry.Code();
	}

	inline void Write(const TSharedRef<FJsonObject>& Root,int32 Code)
	{
		Root->RemoveField(Field);
		if (Code>=1 && Code<=10) { Root->SetNumberField(Field,Code); }
	}
}
