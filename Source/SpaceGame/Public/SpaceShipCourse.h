#pragma once

#include "CoreMinimal.h"
#include "SpaceFlightReplay.h"

class APlanetActor;
struct FSpaceCourseProjector;

// A cockpit snapshot contains just the display quantities. Screen refreshes
// do not copy the two recordings or keep a course alive after release.
struct FSpaceCourseChart
{
	static constexpr int32 Steps = 4;
	FVector2D Track[Steps*spaceflight::course::Legs];
	spaceflight::course::Event Scores[spaceflight::course::Legs]{};
	FVector2D Aircraft = FVector2D::ZeroVector;
	FVector2D Heading = FVector2D::ZeroVector;
	FVector2D Reference = FVector2D::ZeroVector;
	spaceflight::course::Trace Trace = spaceflight::course::Trace::Off;
	spaceflight::course::Guidance Assistance = spaceflight::course::Guidance::Coach;
	spaceflight::course::Corner Corner;
	int32 Gate = 0;
	double ClimbM = 0.;
	double Split = 0.;
	double Score = 0.;
	bool bOrbit = false;
	bool bReference = false;
};

// Exists only while the pilot has an active NAV exercise. The flight path
// and the timing line share the local frame of the initial start gate.
struct FSpaceShipCourse
{
	spaceflight::course::Track Route;
	spaceflight::course::Lap Clock;
	spaceflight::course::Replay Recorder;
	spaceflight::course::Pose Aircraft;
	spaceflight::course::Pose Reference;
	spaceflight::course::Corner Corner;
	TSharedPtr<FSpaceCourseProjector> Projector;
	FSpaceCourseChart ChartBase;
	bool bReference = false;
	bool bPilotDrawn = false;
	bool bBeaconDrawn = false;
	TWeakObjectPtr<APlanetActor> Host;
	FTransform Anchor = FTransform::Identity;
	FTransform OnBody = FTransform::Identity;
	int32 Surveyed = 0;
	double BestSec = 0.;
	bool bPersonalBest = false;

	bool InSurvey() const { return Surveyed < spaceflight::course::Legs; }
	FVector ToWorld(const planet::Vec3d& LocalM) const;
	planet::Vec3d At(const FVector& WorldCm) const;
	planet::Vec3d Direction(const FVector& WorldVector) const;
	void BuildChart();
	TSharedPtr<const FSpaceCourseChart> Chart() const;
};
