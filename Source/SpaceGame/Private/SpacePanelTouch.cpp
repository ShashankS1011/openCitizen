#include "SpacePanelTouch.h"

#include "SpaceCharacter.h"

#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceAnimInstance.h"
#include "SpaceDiegeticScreen.h"

namespace
{
	// Inverse of the display's analytic ray test. Keep the selected UV
	// on the component as an elevator or deck moves under the visitor.
	FTransform PressFrame(const USpaceDiegeticScreenComponent& Screen, double U, double V)
	{
		const FTransform& Face = Screen.GetComponentTransform();
		const FVector2D Size = Screen.PhysicalSizeCm();
		const FVector Point = Face.TransformPosition(FVector(0., (.5-U)*Size.X, (.5-V)*Size.Y));
		return FTransform(FRotationMatrix::MakeFromXZ(-Face.GetUnitAxis(EAxis::X),Face.GetUnitAxis(EAxis::Z)).ToQuat(),Point);
	}
}

bool ASpaceCharacter::CanTouchPanel() const
{
	return bBodyBuilt && bMetaHumanBody && GetMesh() && Item == ESpaceItem::Hands
		&& !Carried && !Courier && !bPlayerSmartClaimActive && !bPlayerCoverClaimActive
		&& !bRiding && !bSeatedInShip && !IsDown() && !IsTraversing() && !IsSurveying()
		&& !Refreshment.bOut && (!Scanner || !Scanner->IsVisible())
		&& EquipTimerSec<=0. && UnequipTimerSec<=0. && MeleeStrikeActiveSec<=0. && MeleeGuardWindowSec<=0.;
}

void ASpaceCharacter::PressPanel(USpaceDiegeticScreenComponent& Screen, FVector2D UV)
{
	static const bool bLegacy = FParse::Param(FCommandLine::Get(), TEXT("LegacyPanelTouch"));
	if (bLegacy || !CanTouchPanel() || !GetWorld() || !GetCharacterMovement() || GetCharacterMovement()->IsFalling()
		|| GetVelocity().SizeSquared()>65.*65. || (PanelStroke.Active() && TouchedPanel.Get()!=&Screen)) { return; }
	const FTransform Contact = PressFrame(Screen, UV.X, UV.Y);
	if (GetActorForwardVector().Dot(Contact.GetUnitAxis(EAxis::X)) < .51) { return; }
	const auto& Body = *GetMesh();
	const double Scale = FMath::Max(.5, Body.GetComponentScale().Z);
	FCollisionQueryParams Query(FName(TEXT("PanelReach")), true, this);
	double Best = 1.e5;
	bool bRightHand = false;
	for (const bool Right : {true,false})
	{
		if (PanelStroke.Active() && Right!=PanelStroke.Start.Right) { continue; }
		const FName ArmName(Right ? TEXT("upperarm_r") : TEXT("upperarm_l"));
		const FName ElbowName(Right ? TEXT("lowerarm_r") : TEXT("lowerarm_l"));
		const FName HandName(Right ? TEXT("hand_r") : TEXT("hand_l"));
		const FName Knuckle(Right ? TEXT("middle_01_r") : TEXT("middle_01_l"));
		if (Body.GetBoneIndex(Knuckle)<0 || Body.GetBoneIndex(ArmName)<0 ||
			Body.GetBoneIndex(ElbowName)<0 || Body.GetBoneIndex(HandName)<0) { continue; }
		const FVector Arm = Body.GetSocketLocation(ArmName);
		const FVector Elbow = Body.GetSocketLocation(ElbowName);
		const FVector Hand = Body.GetSocketLocation(HandName);
		const FVector Delta = -Contact.InverseTransformPositionNoScale(Arm)/Scale;
		const SpacePanelTouch::FArm Layout{{Delta.X, Delta.Y, Delta.Z},
			(FVector::Dist(Arm,Elbow)+FVector::Dist(Elbow,Hand))/Scale,
			FVector::Dist(Body.GetSocketLocation(Knuckle),Hand)/(8.64*Scale)};
		const auto Plan = SpacePanelTouch::Fit(Layout,{UV.X,UV.Y,1.,1.,1.,Right});
		if (!Plan.CanTouch() || Plan.Cost>=Best ||
			!SpacePanelTouch::Fit(Layout,{UV.X,UV.Y,1.,0.,0.,Right}).CanTouch()) { continue; }
		// A visible key may sit just beyond a jamb or beside another
		// visitor. Only animate the arm that can clear the approach.
		const auto& W = Plan.ToWrist;
		const FVector Wrist = Arm + Contact.TransformVectorNoScale(FVector(W.X,W.Y,W.Z))*Scale;
		if (GetWorld()->SweepTestByChannel(Arm,Wrist,FQuat::Identity,ECC_Visibility,
			FCollisionShape::MakeSphere(4.f),Query)) { continue; }
		Best = Plan.Cost;
		bRightHand = Right;
	}
	if (Best>=1.e5) { return; }
	TouchedPanel = &Screen;
	if (PanelStroke.Active()) { PanelStroke.Again(UV.X,UV.Y); }
	else { PanelStroke.Begin(bRightHand,UV.X,UV.Y); }
}

void ASpaceCharacter::TickPanel(USpaceAnimInstance& Pose, double Dt)
{
	const bool bInReach = Pose.Panel.Touch.Weight>0.;
	Pose.Panel.Touch = {};
	auto* Display = TouchedPanel.Get();
	const bool bLive = Display && Display->IsRegistered();
	if (!PanelStroke.Active() || (!bLive && !bInReach) || !CanTouchPanel()
		|| Pose.FieldKit.Active || Pose.bInAir || Pose.Bridge.ScannerGrip>.001f)
	{
		TouchedPanel.Reset();
		PanelStroke = {};
		return;
	}
	// A streamed-out display may vanish under a hand. Withdraw from
	// the last actual point of contact without dereferencing it.
	if (!bLive) { PanelStroke.Withdraw(); }
	PanelStroke.Tick(Dt);
	if (!PanelStroke.Active())
	{
		TouchedPanel.Reset();
		return;
	}
	const auto Current = PanelStroke.Sample();
	const FTransform Contact = bLive ? PressFrame(*Display,Current.U,Current.V) : Pose.Panel.Glass;
	const FVector From = GetActorLocation();
	if (FVector::DistSquared(From,Contact.GetLocation()) > 150.*150.)
	{
		TouchedPanel.Reset();
		PanelStroke = {};
		return;
	}
	if (GetVelocity().SizeSquared()>72.*72. || !bLive || !Display->IsPowered() ||
		Contact.GetUnitAxis(EAxis::X).Dot(GetActorForwardVector())<.46)
	{
		PanelStroke.Withdraw();
	}
	Pose.Panel.Glass = Contact;
	Pose.Panel.Touch = Current;
}
