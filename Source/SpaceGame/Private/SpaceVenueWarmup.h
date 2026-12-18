#pragma once

#include "CoreMinimal.h"
#include <initializer_list>

namespace SpaceVenueWarmup
{
	// Only touch existing registered venue meshes. No synchronous load.
	void Entrance(const TCHAR* Folder,std::initializer_list<const TCHAR*> Parts);
}
