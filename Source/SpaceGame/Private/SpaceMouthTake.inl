// Read the final RigLogic bones in world space. Distances survive a
// moving head and arbitrary planet-up. A voice cue alone does not prove
// that the postprocess graph received or evaluated it.
struct FMouthMeasurements
{
	struct FRange
	{
		double Smallest = 1.e6;
		double Largest = 0.;
		int32 Count = 0;

		void Add(double Cm)
		{
			if (!FMath::IsFinite(Cm) || Cm < 0. || Cm > 25.) { return; }
			Smallest = FMath::Min(Smallest, Cm);
			Largest = FMath::Max(Largest, Cm);
			++Count;
		}
		double TravelMm() const { return Count > 1 ? 10.*(Largest-Smallest) : 0.; }
	};
	FRange Lips;
	FRange Corners;
	FRange Teeth;
	FRange Tongue;
	int32 Detailed = 0;
	int32 Bites = 0;
	int32 Dental = 0;
	int32 Bilabial = 0;
	int32 Spread = 0;

	void Observe(const USkeletalMeshComponent& Face, const USpaceFaceAnimInstance& Rig)
	{
		if (!Rig.bIsSpeaking) { return; }
		const auto Distance = [&Face](const FName A, const FName B, FRange& Range)
		{
			if (Face.GetBoneIndex(A) != INDEX_NONE && Face.GetBoneIndex(B) != INDEX_NONE)
			{
				Range.Add(FVector::Distance(Face.GetSocketLocation(A), Face.GetSocketLocation(B)));
			}
		};
		static const FName Upper(TEXT("FACIAL_C_LipUpper")), Lower(TEXT("FACIAL_C_LipLower"));
		static const FName Left(TEXT("FACIAL_L_LipCorner")), Right(TEXT("FACIAL_R_LipCorner"));
		static const FName Maxilla(TEXT("FACIAL_C_TeethUpper")), Mandible(TEXT("FACIAL_C_TeethLower"));
		static const FName Tip(TEXT("FACIAL_C_Tongue4"));
		Distance(Upper, Lower, Lips);
		Distance(Left, Right, Corners);
		Distance(Maxilla, Mandible, Teeth);
		Distance(Mandible, Tip, Tongue);
		if (Rig.DialogueForm.Timed)
		{
			++Detailed;
			if (Rig.DialogueForm.Bite > .33f) { ++Bites; }
			if (Rig.DialogueForm.Dental > .33f) { ++Dental; }
			if (Rig.DialogueArticulation.Z > .62f) { ++Bilabial; }
			if (Rig.DialogueForm.Spread > .47f) { ++Spread; }
		}
	}

	void Report(int32 Id) const
	{
		UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] MOUTH #%d samples=%d lips=%.2fmm width=%.2fmm jaw=%.2fmm tongue=%.2fmm detailed=%d labial=%d dental=%d press=%d spread=%d"),
			Id, Lips.Count, Lips.TravelMm(), Corners.TravelMm(), Teeth.TravelMm(), Tongue.TravelMm(),
			Detailed, Bites, Dental, Bilabial, Spread);
	}
};
