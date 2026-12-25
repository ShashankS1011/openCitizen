#pragma once

#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "CoreMinimal.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ProceduralMeshComponent.h"
#include "SpaceBodyShape.h"
#include "SpaceMetaHuman.h"
#include "SpaceShoulderRig.h"

/**
 * Where the second weapon is while the first one is in the hands. A belt goes round the chest over whatever they wear, with a plate at the back that the
 * rifle lies flat against and a holster before the belly, where Epic's drawing movement reaches. All of it goes with the breastbone, and by how thick that
 * garment is there (SpaceBodyShape.h): a rifle at one fixed distance hung a hand's breadth behind anybody without a pack.
 */
namespace SpaceFightSling
{
	inline bool Close() { static const bool bOn = !FParse::Param(FCommandLine::Get(), TEXT("PriorSlungClose")); return bOn; }
	inline bool Shows() { static const bool bOn = !FParse::Param(FCommandLine::Get(), TEXT("PriorVisibleSwap")); return bOn; }

	// The change is one captured movement each way (MH_MM_Pistol_Equip begins with the rifle at the shoulder, MH_MM_Rifle_Equip with the pistol; the two
	// "Unequip" are the same again). All in seconds of the clip, which runs a little faster than it was filmed.
	// To the pistol: both hands come down to the belly and let go of the rifle there (.42), which goes round the left flank onto the back; the right one has the
	// pistol off the front of the belt at .53 and brings it up. To the rifle: the right hand is at the belt at .42, the left one fetches the rifle round.
	constexpr double Rate = 1.12, Turns = .50;
	struct FBeats { double Lets, Away, Takes, Comes, Whole; };
	inline FBeats Beats(const bool bToSide) { return bToSide ? FBeats{.42, .30, .52, .10, 1.30} : FBeats{.38, .12, .50, .24, 1.50}; }
	inline double Ease(const double T, const double From, const double Long) { return FMath::SmoothStep(0., 1., FMath::Clamp((T-From)/Long, 0., 1.)); }

	/** Bone space of spine_04: X up, Y ahead, Z to the right. */
	struct FRig { FTransform Long, Side, Flank; double Round[48] = {}; double Back = 16.; bool bHas = false, bPack = false; };

	inline const FName& Bone() { static const FName Name(TEXT("spine_04")); return Name; }

	/** Turned so that the barrel goes along Way with one flank against the body (Out is away from it), the sights to the side of Top. */
	inline FTransform Lies(const FBox& Box, const FVector& Centre, const FVector& Way, const FVector& Out, const FVector& Top)
	{
		const FVector X = Way.GetSafeNormal();
		FVector Y = (Out-X*(Out | X)).GetSafeNormal(), Z = X^Y;
		if ((Z | Top) < 0.) { Y = -Y; Z = -Z; }
		const FQuat Turn(FMatrix(X, Y, Z, FVector::ZeroVector));
		return FTransform(Turn, Centre-Turn.RotateVector(Box.GetCenter()));
	}

	inline const FRig& Of(const USkeletalMeshComponent* Body)
	{
		static TMap<FName, FRig> Known;
		const USkeletalMeshComponent* Wears = SpaceShoulders::Garment(Body);
		const USkeletalMesh* Mesh = Wears ? Wears->GetSkeletalMeshAsset() : nullptr;
		const FName Name = Mesh ? Mesh->GetFName() : NAME_None;
		if (const FRig* Had = Known.Find(Name)) { return *Had; }
		FRig& Rig = Known.Add(Name);
		const SpaceBody::FShape Shape = SpaceBody::ShapeOf(TCHAR_TO_ANSI(*Name.ToString()));
		double Raw[48];
		for (int32 I = 0; I < 48; ++I)
		{
			const double A = I*UE_TWO_PI/48.;
			Raw[I] = 60.;
			for (int32 K = 0; K < 16; ++K)
			{
				const double On = FMath::Cos(A-K*UE_DOUBLE_PI/8.);
				// (The belt lies below the shoulder blades and what is widest there: more by the waist than by the ribs.)
				const double Ribs = Shape.D[SpaceBody::Ribs][K], Low = FMath::Min(Ribs, Shape.D[SpaceBody::Belly][K]);
				if (On > .05) { Raw[I] = FMath::Min(Raw[I], FMath::Lerp(Low, Ribs, .4)/On); }
			}
		}
		for (int32 I = 0; I < 48; ++I) { double Sum = 0.; for (int32 K = -2; K <= 2; ++K) { Sum += Raw[(I+K+48)%48]; } Rig.Round[I] = Sum/5.*.985; }
		Rig.Back = FMath::Max(Shape.D[SpaceBody::Ribs][8], Shape.D[SpaceBody::Chest][8]);
		// (Pilots, guards and the watch have a pack on and webbing of their own: no belt round all that, only the holster; the rifle lies on the pack.)
		Rig.bPack = Shape.D[SpaceBody::Ribs][8]-Shape.D[SpaceBody::Belly][8] > 5.2;
		FSpaceHeldPropMountSpec Long, Side;
		const auto BoxOf = [](const FSpaceHeldPropMountSpec& Spec) { const UStaticMesh* It = Spec.MeshPath ? LoadObject<UStaticMesh>(nullptr, Spec.MeshPath) : nullptr; return It ? It->GetBoundingBox() : FBox(ForceInit); };
		if (!SpaceMetaHuman::FindHeldPropMountSpec(TEXT("weapon_rifle_holstered"), Long) || !SpaceMetaHuman::FindHeldPropMountSpec(TEXT("weapon_pistol_holstered"), Side)) { return Rig; }
		const FBox Rifle = BoxOf(Long), Pistol = BoxOf(Side);
		if (!Rifle.IsValid || !Pistol.IsValid) { return Rig; }
		// Stock at the left shoulder, muzzle at the right hip.
		Rig.Long = Lies(Rifle, FVector(1.5, -(Rig.Back+1.2+Rifle.GetExtent().Y), 1.), FVector(-.80, 0., .60), FVector(0., -1., 0.), FVector(.6, 0., .8));
		// Half way round to it: flat against the left flank, muzzle down and a little ahead. (Turned straight from the one to the other it went through the trunk with its whole length.)
		Rig.Flank = Lies(Rifle, FVector(-3., 0., -(Rig.Round[36]+1.5+Rifle.GetExtent().Y)), FVector(-.93, .37, 0.), FVector(0., 0., -1.), FVector(.37, .93, 0.));
		// Before the belly, the grip to the right where the hand comes down, the barrel to the left and down.
		const FVector Out(0., 1., 0.);
		Rig.Side = Lies(Pistol, FVector(-7., Rig.Round[0]+1.3+Pistol.GetExtent().Y, -1.5), FVector(-.42, 0., -.91), Out, FVector(.91, 0., -.42));
		Rig.bHas = true;
		return Rig;
	}

	struct FSheet
	{
		TArray<FVector> V, N;
		TArray<FVector2D> UV;
		TArray<int32> T;
		void Face(const FVector& A, const FVector& B, const FVector& C, const FVector& D, const FVector& Out)
		{
			const int32 I = V.Num();
			V.Append({A, B, C, D});
			for (int32 K = 0; K < 4; ++K) { N.Add(Out); }
			UV.Append({{0., 0.}, {1., 0.}, {1., 1.}, {0., 1.}});
			if ((((C-A)^(B-A)) | Out) > 0.) { T.Append({I, I+1, I+2, I, I+2, I+3}); } else { T.Append({I, I+2, I+1, I, I+3, I+2}); }
		}
		/** A block with its edges taken off, half sizes along three ways. */
		void Block(const FVector& Mid, const FVector& X, const FVector& Y, const FVector& Z, const FVector& Half, const double Edge)
		{
			const FVector Ax[3] = {X, Y, Z};
			const auto P = [&](const int32 K, const double S, const double A, const double B) // on the face that looks along K
			{
				const int32 I = (K+1)%3, J = (K+2)%3;
				return Mid+Ax[K]*(S*Half[K])+Ax[I]*(A*(Half[I]-Edge))+Ax[J]*(B*(Half[J]-Edge));
			};
			for (int32 K = 0; K < 3; ++K) for (const double S : {-1., 1.}) { Face(P(K, S, -1., -1.), P(K, S, 1., -1.), P(K, S, 1., 1.), P(K, S, -1., 1.), Ax[K]*S); }
			for (int32 K = 0; K < 3; ++K) for (const double S : {-1., 1.}) for (const double U : {-1., 1.})
			{
				// (between the faces along K and the next one)
				const int32 I = (K+1)%3;
				Face(P(K, S, U, -1.), P(K, S, U, 1.), P(I, U, 1., S), P(I, U, -1., S), (Ax[K]*S+Ax[I]*U).GetSafeNormal());
			}
		}
	};

	/** The belt, the plate and the holster. */
	inline UProceduralMeshComponent* Harness(AActor& Owner, USkeletalMeshComponent* Body)
	{
		const FRig& Rig = Of(Body);
		if (!Rig.bHas) { return nullptr; }
		FSheet Web, Hard;
		const auto On = [&](const int32 I, const double Out, const double High) { const double A = (I%48)*UE_TWO_PI/48.; return FVector(High, FMath::Cos(A)*(Rig.Round[I%48]+Out), FMath::Sin(A)*(Rig.Round[I%48]+Out)); };
		constexpr double Low = -7.2, High = -3., Thick = .55;
		for (int32 I = 0; I < 48 && !Rig.bPack; ++I)
		{
			const double A = (I+.5)*UE_TWO_PI/48.;
			const FVector Out(0., FMath::Cos(A), FMath::Sin(A));
			Web.Face(On(I, Thick, Low), On(I+1, Thick, Low), On(I+1, Thick, High), On(I, Thick, High), Out);
			Web.Face(On(I, -1.5, High), On(I+1, -1.5, High), On(I+1, Thick, High), On(I, Thick, High), FVector(1., 0., 0.));
			Web.Face(On(I, -1.5, Low), On(I+1, -1.5, Low), On(I+1, Thick, Low), On(I, Thick, Low), FVector(-1., 0., 0.));
		}
		const FVector Along = FVector(-.80, 0., .60), Behind(0., 1., 0.);
		if (!Rig.bPack) { Hard.Block(FVector(0., -(Rig.Back+.5), .5), Along, Behind, Along^Behind, FVector(10., 1., 3.4), .5); }
		const FQuat Turn = Rig.Side.GetRotation();
		const FVector X = Turn.GetAxisX(), Y = Turn.GetAxisY(), Z = Turn.GetAxisZ();
		Hard.Block(FVector(-7., Rig.Round[0]+.7, -1.5)+X*2., X, Y, Z, FVector(8., .8, 5.), .45);
		UProceduralMeshComponent* Made = NewObject<UProceduralMeshComponent>(&Owner);
		Made->SetMobility(EComponentMobility::Movable);
		Made->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Made->SetCanEverAffectNavigation(false);
		Made->bUseAsyncCooking = false;
		Made->SetupAttachment(Body, Bone());
		Made->RegisterComponent();
		Made->SetCullDistance(9000.f);
		UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Planet/M_Prop.M_Prop"));
		int32 Part = 0;
		for (const FSheet* Each : {&Web, &Hard})
		{
			if (!Each->V.Num()) { ++Part; continue; }
			Made->CreateMeshSection_LinearColor(Part, Each->V, Each->T, Each->N, Each->UV, TArray<FLinearColor>(), TArray<FProcMeshTangent>(), false);
			if (Base)
			{
				UMaterialInstanceDynamic* Surface = UMaterialInstanceDynamic::Create(Base, Made);
				Surface->SetVectorParameterValue(TEXT("Color"), Part == 0 ? FLinearColor(.030f, .031f, .034f) : FLinearColor(.052f, .054f, .058f));
				Surface->SetVectorParameterValue(TEXT("Glow"), FLinearColor::Black);
				Surface->SetScalarParameterValue(TEXT("Metallic"), 0.f);
				Surface->SetScalarParameterValue(TEXT("Roughness"), Part == 0 ? .88f : .52f);
				Made->SetMaterial(Part, Surface);
			}
			++Part;
		}
		return Made;
	}

	/** Between lying in its place (0) and being in the hand (1), round by Over on the way. Hand: that one, in the space of the bone. */
	inline void Put(UStaticMeshComponent& Part, const FTransform& Rest, const FTransform& Hand, const double K, const FVector& Over)
	{
		const FVector At = FMath::Lerp(Rest.GetLocation(), Hand.GetLocation(), K)+Over*(4.*K*(1.-K));
		Part.SetRelativeTransform(FTransform(FQuat::Slerp(Rest.GetRotation(), Hand.GetRotation(), K), At, FVector::OneVector));
	}
	/** The same, by way of a third place that it comes through at a half. */
	inline void PutRound(UStaticMeshComponent& Part, const FTransform& Rest, const FTransform& Half, const FTransform& Hand, const double K)
	{
		const FVector At = Rest.GetLocation()*((1.-K)*(1.-2.*K))+Half.GetLocation()*(4.*K*(1.-K))+Hand.GetLocation()*(K*(2.*K-1.));
		const FQuat Turn = K < .5 ? FQuat::Slerp(Rest.GetRotation(), Half.GetRotation(), 2.*K) : FQuat::Slerp(Half.GetRotation(), Hand.GetRotation(), 2.*K-1.);
		Part.SetRelativeTransform(FTransform(Turn, At, FVector::OneVector));
	}
	inline FTransform InHand(const USkeletalMeshComponent& Body, const USceneComponent* Held, const FTransform& Else) { return Held ? Held->GetComponentTransform().GetRelativeTransform(Body.GetSocketTransform(Bone())) : Else; }

	inline UStaticMeshComponent* Hang(AActor& Owner, USkeletalMeshComponent* Body, const TCHAR* Mount)
	{
		FSpaceHeldPropMountSpec Spec;
		UStaticMesh* Shape = SpaceMetaHuman::FindHeldPropMountSpec(FName(Mount), Spec) && Spec.MeshPath ? LoadObject<UStaticMesh>(nullptr, Spec.MeshPath) : nullptr;
		if (!Shape) { return nullptr; }
		UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(&Owner);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetCanEverAffectNavigation(false);
		Part->SetGenerateOverlapEvents(false);
		Part->SetStaticMesh(Shape);
		Part->SetupAttachment(Body, Bone());
		Part->RegisterComponent();
		return Part;
	}
}
