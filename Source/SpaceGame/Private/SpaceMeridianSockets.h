#pragma once

#include "SpacePlaceLayer.h"
#include "SpaceMeridianBuried.h"

namespace SpaceMeridianSockets
{
	// Exact replacement mesh only. The city also reuses its original lamp
	// in different layers. Never remove an instance row from the report.
	inline bool IsBuried(const FString& Site, const FString& Mesh,
		const SpacePlaceLayer::FRows& Row, const SpacePlaceLayer::FDoc& Report)
	{
		using namespace SpacePlaceLayer;
		if (Site != TEXT("meridian_next_v2")
			|| Mesh != TEXT("/Game/Art/Modular/MeridianFittings/SM_ft01_boulevard_lamp.SM_ft01_boulevard_lamp")
			|| !Numbers(&Row, 6)) { return false; }

		const double X = Row[2]->AsNumber(), Y = Row[3]->AsNumber(), Z = Row[4]->AsNumber();
		for (const FMount& Hole : Survey)
		{
			if (FMath::Abs(X - Hole.X) > .00051 || FMath::Abs(Y - Hole.Y) > .00051
				|| FMath::Abs(Z - Hole.Z) > .00051 || FMath::Abs(Row[5]->AsNumber() - Hole.Yaw) > .00051) { continue; }
			// No active point lamp here in this survey. A later placement
			// must retain its fixture even before the survey is regenerated.
			const FRows* Lights = nullptr;
			if (!Report->TryGetArrayField(TEXT("lights"), Lights)) { return false; }
			for (const auto& Item : *Lights)
			{
				const FDoc* Lamp = nullptr;
				const FRows* At = nullptr;
				if (Item && Item->TryGetObject(Lamp) && *Lamp
					&& (*Lamp)->TryGetArrayField(TEXT("point"), At) && Numbers(At, 3)
					&& FMath::Abs((*At)[0]->AsNumber() - X) < .01
					&& FMath::Abs((*At)[1]->AsNumber() - Y) < .01
					&& FMath::Abs((*At)[2]->AsNumber() - Z - 5.8) < .01) { return false; }
			}
			return true;
		}
		return false;
	}
}
