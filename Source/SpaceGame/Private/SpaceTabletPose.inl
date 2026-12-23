// A tablet on the left hand, palm up beneath it: carried against the ribs on the way somewhere, brought up to
// be read, and let down a little when they look away from it. The tablet goes where it should be and the hand
// follows from the way it is held. Component space: +X the body's left, +Y forward, +Z up.

/** Read: 0 carried, 1 up in front of them. Glance: how far the eyes are off it. Tap: the right hand's work on the glass. */
void ApplyTabletHold(FCompactPose& Pose, const float Hold, const float Read, const float Glance, const SpacePanelTouch::FSample& Tap)
{
	if (Hold <= .001f) { return; }
	const auto Chest = FindCompactBone(Pose,TEXT("spine_05")), Skull = FindCompactBone(Pose,TEXT("head")), Hand = FindCompactBone(Pose,TEXT("hand_l"));
	if (!Chest.IsValid() || !Skull.IsValid() || !Hand.IsValid()) { return; }
	const FVector Sternum = GetBoneCompTransform(Pose,Chest).GetLocation();
	const FVector Eyes = GetBoneCompTransform(Pose,Skull).GetLocation() + FVector(0.,9.,7.);
	const double Up = FMath::SmoothStep(0.,1.,static_cast<double>(Read)), Off = FMath::Clamp(static_cast<double>(Glance),0.,1.);
	// Screen: X into the glass, Z towards the top of it.
	const auto Facing = [](const FVector& Out, const FVector& Top)
	{
		return FRotationMatrix::MakeFromXZ(-Out, Top).ToQuat();
	};
	const FVector CarryAt = Sternum + FVector(20.,15.,-27.);
	const FQuat Carry = Facing(FVector(-.72,-.18,.67).GetSafeNormal(), FVector(-.12,1.,.16));
	const FVector ReadAt = Sternum + FVector(5.,31.,-15.) + Off*FVector(3.,-4.,-7.);
	// Turned to the eyes, though never quite square to them.
	const FVector ToEyes = (Eyes - ReadAt).GetSafeNormal();
	const FQuat Look = Facing((ToEyes + FVector(0.,-.05,.16) + Off*FVector(0.,.12,.22)).GetSafeNormal(), FVector(-.06,.8,.6));
	const FVector Middle = FMath::Lerp(CarryAt, ReadAt, Up);
	const FQuat Screen = FQuat::Slerp(Carry, Look, Up).GetNormalized();
	// The model's own axes: its glass is on -Z, the top of the picture on -Y.
	const FQuat Tablet = FRotationMatrix::MakeFromXY(-Screen.GetRightVector(), -Screen.GetUpVector()).ToQuat();
	const FTransform Held = SpaceMetaHuman::TabletInHandL();
	const FQuat Wrist = (Tablet*Held.GetRotation().Inverse()).GetNormalized();
	const FVector Target = Middle - Wrist.RotateVector(Held.GetLocation());
	SolveTwoBoneLimbIK(Pose,TEXT("upperarm_l"),TEXT("lowerarm_l"),TEXT("hand_l"),Target,FVector(.42,-.62,-.80),Hold);
	SetBoneCompRotation(Pose,Hand,FQuat::Slerp(GetBoneCompTransform(Pose,Hand).GetRotation(),Wrist,Hold).GetNormalized());
	// Flat under it, the finger ends just turned up over the far edge and the thumb along the near one.
	const FHandFingerCurlSpec Grip = {{18.f,14.f,10.f},{8.f,12.f,14.f},{8.f,13.f,15.f},{10.f,15.f,16.f},{13.f,17.f,17.f}};
	ApplyOneHandFingerCurl(Pose,false,Grip,Hold);

	if (Tap.Weight > .001 && Up > .6)
	{
		USpaceAnimInstance::FPanelAnimation Press;
		Press.Touch = Tap;
		Press.Touch.Right = true;
		Press.Touch.Weight = Tap.Weight*FMath::SmoothStep(.6,.95,Up)*Hold;
		const FVector Centre = GetBoneCompTransform(Pose,Hand).TransformPositionNoScale(Held.GetLocation());
		Press.Glass = FTransform(Screen, Centre - Screen.GetForwardVector()*1.25
			+ Screen.GetRightVector()*((Tap.U-.5)*12.) - Screen.GetUpVector()*((Tap.V-.5)*15.));
		ApplyPanelPress(Pose,Press);
	}
}
