#pragma once

#include "SpaceSurvey.h"
#include "SpaceReceiverMotion.h"

class ASpaceCharacter;
class APlanetActor;
class UTextureRenderTarget2D;
class UWorld;
struct FSpacePaint;

/** Game-thread state. None of the render resources are retained here.
 * Character owns those and the anim proxy receives two value types. */
struct FSpaceReceiver
{
	enum class EKind : uint8 { Empty, Ground, Crate, Ship, Panel, Rack };
	struct FTarget
	{
		EKind Kind = EKind::Empty;
		uint32 Id = 0;
		FVector At = FVector::ZeroVector;
		double DistanceM = 0.;
		SpaceSurvey::FSite Reading;
		FString Title;
		FString Top;
		FString Bottom;
		FString Detail;
		FString Hint;
	};
	FTarget Target;
	SpaceSurvey::FLock Lock;
	SpaceReceiverMotion::FLift Lift;
	FVector Anchor = FVector::ZeroVector;
	FString Message;
	FString Navigation;
	FVector2D Needle = FVector2D::ZeroVector; // forward is up on the glass
	double Raise = 0.;
	double Time = 0.;
	double Refresh = 0.;
	double Notice = 0.;
	double Query = 0.;
	double Moment = 0.;
	double Reading = 0.;
	float Nits = 0.f;
	int32 Leaf = INDEX_NONE;
	bool bOpen = false;
	bool bButton = false;
	bool bWaitForRelease = false;

	static FTarget Read(const ASpaceCharacter& Walker, const APlanetActor& Planet, const SpaceSurvey::FBook& Book, int32 Day);
	bool Scan(const ASpaceCharacter& Walker, const APlanetActor& Planet, SpaceSurvey::FBook& Book,
		int32 Day, double Dt, bool bPressed);
	void Paint(const FSpacePaint& Draw, const SpaceSurvey::FBook& Book) const;
	void Draw(UWorld* World, UTextureRenderTarget2D* Page, const SpaceSurvey::FBook& Book) const;
};
