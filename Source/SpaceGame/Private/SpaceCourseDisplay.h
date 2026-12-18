#pragma once

#include "CoreMinimal.h"

class ASpaceShip;
struct FSpacePaint;
struct FSpaceShipCourse;

namespace SpaceCourseDisplay
{
	void Draw(const FSpacePaint& Paint, const ASpaceShip& Ship, const FSpaceShipCourse& Run,
		float Width, float Height, TFunctionRef<bool(const FVector&, FVector2D&)> Project);
}
