// Someone at a bench, a console or a counter (SpaceBenchWork.h). The trunk goes first, with the other
// smart-object poses; the hands are solved last of all, so nothing done to the chest since moves them.

/** The trunk leans and turns, the weight goes from foot to foot, and both feet stay where they are. */
void ApplyBenchTrunk(FCompactPose& Pose, const FSmartObjectPoseParams& Params)
{
	const SpaceBenchWork::FBody& Body = Params.Work.Body;
	const double Much = FMath::SmoothStep(0., 1., static_cast<double>(Params.HandIKAlpha*Params.FacesWork));
	if (Much <= .001) { return; }
	const FCompactPoseBoneIndex Hips = FindCompactBone(Pose, TEXT("pelvis"));
	const FCompactPoseBoneIndex Feet[2] = {FindCompactBone(Pose, TEXT("foot_l")), FindCompactBone(Pose, TEXT("foot_r"))};
	// A low bench is worked at with the back bent; straightening up is still straightening up.
	const double Surface = .5*(Params.LeftHandLocalCm.Z + Params.RightHandLocalCm.Z);
	const double Stoop = FMath::Clamp((98.-Surface)*.011, 0., .36)*FMath::Clamp((Body.Lean+.02)/.10, 0., 1.);
	const double Lean = (Body.Lean + Stoop)*Much, Turn = Body.Turn*Much, Side = Body.Side*Much;
	if (Hips.IsValid() && Feet[0].IsValid() && Feet[1].IsValid())
	{
		const FTransform Planted[2] = {GetBoneCompTransform(Pose, Feet[0]), GetBoneCompTransform(Pose, Feet[1])};
		// The hips go back as the head goes forward, and over whichever foot has the weight.
		const FVector Shift(-3.1*Side, -13.*Lean, -.7*FMath::Abs(Side) - 5.*Lean*Lean);
		const FCompactPoseBoneIndex Above = Pose.GetParentBoneIndex(Hips);
		Pose[Hips].AddToTranslation(Above.IsValid() ? GetBoneCompTransform(Pose, Above).InverseTransformVector(Shift) : Shift);
		const FQuat Tilt = FQuat(FVector::ForwardVector, -.30*Lean)*FQuat(FVector::RightVector, -.030*Side)*FQuat(FVector::UpVector, .25*Turn);
		ApplyCompSpaceDeltaRotation(Pose, TEXT("pelvis"), Tilt);
		static const FName Legs[2][3] = {{TEXT("thigh_l"), TEXT("calf_l"), TEXT("foot_l")}, {TEXT("thigh_r"), TEXT("calf_r"), TEXT("foot_r")}};
		for (int32 Leg = 0; Leg < 2; ++Leg)
		{
			SolveTwoBoneLimbIK(Pose, Legs[Leg][0], Legs[Leg][1], Legs[Leg][2], Planted[Leg].GetLocation(), FVector(Leg ? -.12 : .12, .98, .10), 1.f);
			SetBoneCompRotation(Pose, Feet[Leg], Planted[Leg].GetRotation());
		}
	}
	const TCHAR* Back[] = {TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03"), TEXT("spine_04")};
	const float Shares[] = {.24f, .30f, .28f, .18f};
	ApplyDistributedLookAt(Pose, static_cast<float>(.75*Turn), static_cast<float>(-.70*Lean), Back, Shares, 4, static_cast<float>(.040*Side));
	// The neck gives some of the bow back: they are looking at the work, not at their own feet.
	const TCHAR* Neck[] = {TEXT("neck_01"), TEXT("neck_02"), TEXT("head")};
	const float Ease[] = {.34f, .30f, .36f};
	ApplyDistributedLookAt(Pose, static_cast<float>(Body.Glance*Much), static_cast<float>(.42*Lean - Body.Nod*Much), Neck, Ease, 3);
}
