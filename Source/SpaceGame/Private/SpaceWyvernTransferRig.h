#pragma once

#include "CoreMinimal.h"
#include "SpaceWyvernTransfer.h"
#include "SpaceWyvernFaceplate.h"
#include "SpaceWyvernWorkLight.h"

class ASpaceCharacter;
class ASpaceShip;
class UMaterialInstanceDynamic;
class USpaceAnimInstance;
class USpaceDiegeticScreenComponent;
class UStaticMesh;
class UStaticMeshComponent;
struct FSpaceShipErgonomicPoseTarget;

// Optional P01 equipment. Only the ship actor writes this state. It sends
// the proxy ordinary world-space effector targets, never scene components.
struct FSpaceWyvernTransfer
{
	static TSharedPtr<FSpaceWyvernTransfer> Build(UStaticMeshComponent& Hull, UStaticMeshComponent& Chair,
		TFunctionRef<UStaticMesh*(const TCHAR*)> Load);
	void Remove();
	void Begin(const ASpaceShip& Ship, const ASpaceCharacter& Character, const FVector& EyeM);
	void CaptureHands(const ASpaceShip& Ship,const ASpaceCharacter& Character);
	void Reset();
	bool Centre(double& Yaw,double& Pitch,double Dt);
	void StopCentring() { RecoveryS=0.; }
	double AlignView(const FQuat& From,bool bRising);
	void Advance(double T, double HeightM);
	void Position(bool bMoving);
	void Illuminate(const ASpaceShip& Ship, double Dt);
	float PedalLumens() const { return Crossbar.Output(); }
	float ReleaseLumens() const { return ChairTask.Output(); }
	void Fit(const ASpaceShip& Ship, USpaceAnimInstance& Anim, FSpaceShipErgonomicPoseTarget& Pose, bool bMoving) const;

	const UStaticMeshComponent* Paddle(int32 Side) const;
	const UStaticMeshComponent* Pedal(int32 Side) const;
	int32 LatchCount(int32 Side) const { return Contacts[Side]; }
	int32 LampLevel(int32 Side) const { return Setting[Side]; }

	// A request is for one physical control, panel and pilot. A new
	// pilot or a replacement panel can never inherit a waiting tap.
	struct FTap
	{
		int32 Key = INDEX_NONE;
		TWeakObjectPtr<ASpaceCharacter> Operator;
		TWeakObjectPtr<USpaceDiegeticScreenComponent> Panel;
		TWeakObjectPtr<UStaticMeshComponent> Cap;
	};
	struct FHand
	{
		FTap Active;
		FTap Waiting;
		double ReturnS = 0.;
		bool bApplied = false;
		int32 Applied = 0;
		int32 Aborted = 0;
		void Release();
		void Cancel();
		bool Busy() const { return Active.Key!=INDEX_NONE || Waiting.Key!=INDEX_NONE; }
	} Hands[2];
	// The delayed HEAT page applies one action across both panels.
	// Keep its owner and display until the glove meets the glass.
	FTap Cooling;
	FTap Turning;
	wyvern::faceplate::Wheel Governor;

	wyvern::transfer::Controls Inputs;
	wyvern::transfer::Approach Timing;
	wyvern::transfer::Start Entry;
	wyvern::transfer::Frame Motion;
	wyvern::transfer::Body OperatorPose{};

private:
	enum EPart { PadPair, Floor, PortRelease, StarboardRelease, PortPedal, StarboardPedal, Parts };
	TWeakObjectPtr<UStaticMeshComponent> Meshes[Parts];
	TWeakObjectPtr<UMaterialInstanceDynamic> Lens[2];
	int32 Setting[2] = {-1,-1};
	int32 Contacts[2] = {0,0};
	bool bHeld[2] = {};
	FTransform Releasing[2];
	float FinishReach[2] = {};
	FVector2D DownAngle = FVector2D::ZeroVector;
	double RecoveryS = 0.;
	double LastYaw = -2.;
	FSpaceWyvernWorkLight Crossbar;
	FSpaceWyvernWorkLight ChairTask;
	double BoardingGain = 0.;
};
