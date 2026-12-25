#pragma once

#include "SpaceFightTake.h"

/**
 * AutoQA takes of the rest of a fight: hit, thrown down, lamed, charges thrown and run from, somebody down fetched in and patched up,
 * giving up, and what they do when it is over. A take sets out who is there and may shoot at them; what they do about it is their own.
 */
struct FSpaceActTake : FSpaceFightTake
{
	static constexpr int32 Struck = 840, Blown = 841, Lamed = 842, Charge = 843, Fallen = 844, Yields = 845, Over = 846, Ground = 847, Whole = 848, Bystanders = 849, RunDry = 850, Flat = 851, Free = 852, Cost = 853, Shots1 = 854, AtArms = 855, Drops = 856;
	static bool Is(const int32 Id) { return Id >= Struck && Id <= Drops; }

	void Begin(int32 Id, ASpaceGameMode& Game, ASpaceBattle* Battle, APlanetActor* Planet, ASpaceCharacter& Walker, int32 Owner, const FVector& CentreCm, const FVector& Ahead, const FVector& Up);
	void Move(int32 Id, ACameraActor& Camera, const FString& ShotDir, double Time, double Dt, double Duration);
	bool End(int32 Id, const FString& ShotDir, FString& Note);

private:
	struct FWatch
	{
		FVector Head[2] = {FVector::ZeroVector, FVector::ZeroVector};
		int32 Frames = 0, Near = 0; // since they were first seen, and since the camera was close enough to see a jump
		TMap<int32, double> Did;    // when each act was last under way
		int32 Phase = -1;
		bool bLay = false;          // laid out by hand the frame before
	};
	struct FTally { int32 Times = 0; double First = 0.; TSet<FString> Who; };
	void Count(ASpaceNpc& Who, FWatch& Eye, double Time);
	TMap<int32, FTally> Tally;
	TMap<TWeakObjectPtr<ASpaceNpc>, FWatch> Watches;
	TArray<TWeakObjectPtr<ASpaceNpc>> Others;
	double HelpSide = 1.; // which side the helper is filmed from
	int32 Step1 = 0, Union = 0, Jumps = 0, Turn = 0;
	bool bBegun = false; // the first look has been
	int32 FarJumps = 0, Told = 0, Sent = 0;
	double FarJump = 0., IdleFor = 0., Fought = 0.;
	double NextAt = 0., ShownAt = 0., Deepest = 0., Jump = 0., DeepAt = 0., JumpAt = 0.;
	FString DeepIn = TEXT("-"), JumpBy = TEXT("-");
	TWeakObjectPtr<ASpaceNpc> Shown;
	// Somebody who gave up with a weapon still in or on a hand, and people closer than half a metre who have no business with one another.
	int32 FullHands = 0, Pressed1 = 0;
	double Nearest = 1.e9;
	FString FullOf = TEXT("-"), NearestTo = TEXT("-");
	// What the pose of every fighter in every frame costs: the game's own time with it and without, a few seconds each in turn.
	TArray<float> Dropping[3]; // (the game's time: nobody falling, six by clip, six by weight)
	TArray<float> Costs[2], Draws, Cards; // (the last two: render thread and graphics card, posed every frame)
	int32 Window = -1, Settled = 0, Bodies = 0, Close = 0;
	// (Who to send more people in with, in the free one.)
	ASpaceGameMode* Host = nullptr; ASpaceBattle* Fight = nullptr; APlanetActor* Ball = nullptr;
	int32 OwnerSide = 0; double NextIn = 5., Gone[2] = {-1., -1.};
};
