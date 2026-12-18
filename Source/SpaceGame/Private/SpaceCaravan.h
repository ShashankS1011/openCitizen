#pragma once

#include <memory>
#include "CoreMinimal.h"
#include "PlanetYards.h"

class ASpaceSite;
class APlanetActor;

namespace SpaceCaravan
{
	std::shared_ptr<const planet::YardGrading> AddYards(ASpaceSite& Site, APlanetActor& Planet, bool bGrade);

	// Only for the QA views. Records clearance from visible geometry
	// once the view has settled, independently of placement calculations.
	bool GroundCheck(ASpaceSite& Site, APlanetActor& Planet, const FVector& Eye, FString& Note);
}
