#!/usr/bin/env python3
"""Offline Verification & Native Clang++ -Werror Gate Suite for Ship Cockpit, HOTAS, Turret,
Engineering, Crew Bunk & Zero-G EVA Ergonomic Pose/IK Solver (`SpaceShipErgonomicAnim`).

`Tools/tests/test_ship_ergonomic_anim.py`

Validates:
  1. Balanced C++ syntax, IWYU include order, zero forbidden helpers (`FMath::Hypot`, `sizeof(`),
     and strict UE 5.8 UHT safety (`UENUM : uint8`, `USTRUCT` `GENERATED_BODY()`, UHT-safe UPROPERTYs).
  2. Millimeter-accurate parity against live `Content/Animation/SmartObjects/ergonomic_standards.json`,
     `Content/Animation/SmartObjects/combat_cover_and_weapon_stances.json`, and
     `Source/SpaceGame/Private/SpaceShip.cpp` (`BuildCockpitMfds` offsets) across all 8 V7 ship hulls.
  3. Complete public C++ API contract (`ESpaceShipStationAnimMode`, `ESpaceErgonomicFingerGripPreset`,
     `FSpacePilotFlightInputs`, `FSpaceShipErgonomicPoseTarget`, `FSpaceShipErgonomicSolver`,
     `ComputeStationWorldTargets`).
  4. Native `clang++ -std=c++20 -Wall -Wextra -Werror -Wshadow` compilation and live execution of
     `SpaceShipErgonomicAnim.cpp` + `SpaceShipErgonomicAnimTest.cpp` (`FSpaceShipErgonomicAnimTest::RunTest`)
     with a true 6-DOF UE 5.8 LWC quaternion/transform math shim.

Usage:
    python3 Tools/tests/test_ship_ergonomic_anim.py -v
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
ANIM_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceShipErgonomicAnim.h"
ANIM_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShipErgonomicAnim.cpp"
ANIM_TEST_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "Tests" / "SpaceShipErgonomicAnimTest.cpp"
SPACE_SHIP_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShip.cpp"
ERGONOMIC_JSON = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "ergonomic_standards.json"
COMBAT_JSON = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "combat_cover_and_weapon_stances.json"

EXPECTED_8_V7_SHIPS = (
    "bastion_v7",
    "foundry_v7",
    "halcyon_v7",
    "kestrel_v7",
    "nightjar_v7",
    "shrike_v7",
    "sovereign_v7",
    "wyvern_v7",
)


def strip_cpp_comments_and_strings(src: str) -> str:
    out: list[str] = []
    i = 0
    n = len(src)
    while i < n:
        c = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if c == "/" and nxt == "/":
            i += 2
            while i < n and src[i] != "\n":
                i += 1
        elif c == "/" and nxt == "*":
            i += 2
            while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                if src[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
        elif c in ('"', "'"):
            quote = c
            out.append(quote)
            i += 1
            while i < n and src[i] != quote:
                if src[i] == "\\" and i + 1 < n:
                    if src[i + 1] == "\n":
                        out.append("\n")
                    i += 2
                else:
                    if src[i] == "\n":
                        out.append("\n")
                    i += 1
            if i < n:
                out.append(quote)
                i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def parse_cpp_enum(src: str, enum_name: str) -> list[str]:
    m = re.search(rf"enum\s+class\s+{re.escape(enum_name)}\s*:\s*uint8\s*\{{([^}}]+)\}}", src, re.S)
    if not m:
        raise AssertionError(f"Could not find `enum class {enum_name} : uint8`")
    body = re.sub(r"//.*", "", m.group(1))
    return [tok.split("=")[0].strip() for tok in body.split(",") if tok.strip()]


def parse_inline_constexpr_float(src: str, name: str) -> float:
    m = re.search(
        rf"inline\s+constexpr\s+float\s+{re.escape(name)}\s*=\s*([+-]?[0-9.]+)f?\s*;",
        src,
    )
    if not m:
        raise AssertionError(f"Could not find `inline constexpr float {name}`")
    return float(m.group(1))


# True UE 5.8 LWC CoreMinimal.h math shim (exact UE5 FRotator <-> FQuat <-> FTransform 6-DOF algebra).
UE_SHIM_HEADER = r"""#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <string>
#include <utility>

using int32 = std::int32_t;
using uint8 = std::uint8_t;
using uint32 = std::uint32_t;
using TCHAR = char;

#define SPACEGAME_API
#define UENUM(...)
#define USTRUCT(...)
#define UCLASS(...)
#define UPROPERTY(...)
#define UFUNCTION(...)
#define GENERATED_BODY()
#define TEXT(x) x
#define WITH_DEV_AUTOMATION_TESTS 1

inline constexpr float PI = 3.1415926535897932f;
inline constexpr double UE_PI = 3.14159265358979323846;
inline constexpr float KINDA_SMALL_NUMBER = 1.0e-4f;
inline constexpr double UE_SMALL_NUMBER = 1.0e-8;

struct FString
{
	std::string Data;
	FString() = default;
	FString(const char* InStr) : Data(InStr ? InStr : "") {}
	const char* operator*() const { return Data.c_str(); }
};

namespace FMath
{
	template <typename T>
	T Clamp(T Val, T MinVal, T MaxVal) { return std::max(MinVal, std::min(Val, MaxVal)); }
	template <typename T>
	T Max(T A, T B) { return (A > B) ? A : B; }
	template <typename T>
	T Min(T A, T B) { return (A < B) ? A : B; }
	template <typename T>
	T Abs(T V) { return std::abs(V); }
	template <typename T>
	T Sign(T V) { return (V > T(0)) ? T(1) : ((V < T(0)) ? T(-1) : T(0)); }
	template <typename T, typename U>
	T Lerp(const T& A, const T& B, U Alpha) { return A + (B - A) * Alpha; }

	inline bool IsFinite(float V) { return std::isfinite(V); }
	inline bool IsFinite(double V) { return std::isfinite(V); }
	inline float Sin(float V) { return std::sin(V); }
	inline double Sin(double V) { return std::sin(V); }
	inline float Cos(float V) { return std::cos(V); }
	inline double Cos(double V) { return std::cos(V); }
	inline float Fmod(float X, float Y) { return std::fmod(X, Y); }
	inline double Fmod(double X, double Y) { return std::fmod(X, Y); }
	inline float DegreesToRadians(float Deg) { return Deg * (PI / 180.0f); }
	inline double DegreesToRadians(double Deg) { return Deg * (UE_PI / 180.0); }
	inline bool IsNearlyEqual(float A, float B, float Tol = 1.0e-4f) { return std::abs(A - B) <= Tol; }
	inline bool IsNearlyEqual(double A, double B, double Tol = 1.0e-4) { return std::abs(A - B) <= Tol; }
}

struct FVector
{
	double X = 0.0;
	double Y = 0.0;
	double Z = 0.0;

	static const FVector ZeroVector;
	static const FVector UpVector;
	static const FVector ForwardVector;
	static const FVector RightVector;

	FVector() = default;
	FVector(double InX, double InY, double InZ) : X(InX), Y(InY), Z(InZ) {}

	FVector operator+(const FVector& O) const { return FVector(X + O.X, Y + O.Y, Z + O.Z); }
	FVector operator-(const FVector& O) const { return FVector(X - O.X, Y - O.Y, Z - O.Z); }
	FVector operator-() const { return FVector(-X, -Y, -Z); }
	FVector operator*(double S) const { return FVector(X * S, Y * S, Z * S); }

	double SizeSquared() const { return X * X + Y * Y + Z * Z; }
	double Size() const { return std::sqrt(SizeSquared()); }
	bool Equals(const FVector& O, double Tol = 1.0e-4) const
	{
		return std::abs(X - O.X) <= Tol && std::abs(Y - O.Y) <= Tol && std::abs(Z - O.Z) <= Tol;
	}

	static FVector CrossProduct(const FVector& A, const FVector& B)
	{
		return FVector(
			A.Y * B.Z - A.Z * B.Y,
			A.Z * B.X - A.X * B.Z,
			A.X * B.Y - A.Y * B.X);
	}
	static double Dist(const FVector& A, const FVector& B) { return (A - B).Size(); }
};

inline const FVector FVector::ZeroVector(0.0, 0.0, 0.0);
inline const FVector FVector::UpVector(0.0, 0.0, 1.0);
inline const FVector FVector::ForwardVector(1.0, 0.0, 0.0);
inline const FVector FVector::RightVector(0.0, 1.0, 0.0);

struct FQuat;

struct FRotator
{
	double Pitch = 0.0;
	double Yaw = 0.0;
	double Roll = 0.0;

	static const FRotator ZeroRotator;
	FRotator() = default;
	FRotator(double InPitch, double InYaw, double InRoll) : Pitch(InPitch), Yaw(InYaw), Roll(InRoll) {}

	FQuat Quaternion() const;
};

inline const FRotator FRotator::ZeroRotator(0.0, 0.0, 0.0);

struct FQuat
{
	double X = 0.0;
	double Y = 0.0;
	double Z = 0.0;
	double W = 1.0;

	FQuat() = default;
	FQuat(double InX, double InY, double InZ, double InW) : X(InX), Y(InY), Z(InZ), W(InW) {}

	FQuat GetNormalized() const
	{
		const double Len = std::sqrt(X * X + Y * Y + Z * Z + W * W);
		if (Len <= UE_SMALL_NUMBER)
		{
			return FQuat(0.0, 0.0, 0.0, 1.0);
		}
		const double Inv = 1.0 / Len;
		return FQuat(X * Inv, Y * Inv, Z * Inv, W * Inv);
	}

	FQuat Inverse() const
	{
		const FQuat N = GetNormalized();
		return FQuat(-N.X, -N.Y, -N.Z, N.W);
	}

	FQuat operator*(const FQuat& B) const
	{
		return FQuat(
			W * B.X + X * B.W + Y * B.Z - Z * B.Y,
			W * B.Y - X * B.Z + Y * B.W + Z * B.X,
			W * B.Z + X * B.Y - Y * B.X + Z * B.W,
			W * B.W - X * B.X - Y * B.Y - Z * B.Z);
	}

	FVector RotateVector(const FVector& V) const
	{
		const FVector Q(X, Y, Z);
		const FVector T = FVector::CrossProduct(Q, V) * 2.0;
		return V + T * W + FVector::CrossProduct(Q, T);
	}

	FVector UnrotateVector(const FVector& V) const
	{
		return Inverse().RotateVector(V);
	}

	double AngularDistance(const FQuat& Other) const
	{
		const FQuat A = GetNormalized();
		const FQuat B = Other.GetNormalized();
		const double Dot = std::min(1.0, std::abs(A.X * B.X + A.Y * B.Y + A.Z * B.Z + A.W * B.W));
		return 2.0 * std::acos(Dot);
	}

	static FQuat Slerp(const FQuat& Q1In, const FQuat& Q2In, double Alpha)
	{
		FQuat Q1 = Q1In.GetNormalized();
		FQuat Q2 = Q2In.GetNormalized();
		double Dot = Q1.X * Q2.X + Q1.Y * Q2.Y + Q1.Z * Q2.Z + Q1.W * Q2.W;
		if (Dot < 0.0)
		{
			Dot = -Dot;
			Q2 = FQuat(-Q2.X, -Q2.Y, -Q2.Z, -Q2.W);
		}
		if (Dot > 0.9995)
		{
			return FQuat(
				Q1.X + (Q2.X - Q1.X) * Alpha,
				Q1.Y + (Q2.Y - Q1.Y) * Alpha,
				Q1.Z + (Q2.Z - Q1.Z) * Alpha,
				Q1.W + (Q2.W - Q1.W) * Alpha).GetNormalized();
		}
		const double Theta0 = std::acos(std::clamp(Dot, -1.0, 1.0));
		const double SinTheta0 = std::sin(Theta0);
		const double S0 = std::sin((1.0 - Alpha) * Theta0) / SinTheta0;
		const double S1 = std::sin(Alpha * Theta0) / SinTheta0;
		return FQuat(
			S0 * Q1.X + S1 * Q2.X,
			S0 * Q1.Y + S1 * Q2.Y,
			S0 * Q1.Z + S1 * Q2.Z,
			S0 * Q1.W + S1 * Q2.W).GetNormalized();
	}

	FRotator Rotator() const
	{
		// Exact UE5 TQuat<double>::Rotator() formula
		const double SingularityTest = Z * X - W * Y;
		const double YawY = 2.0 * (W * Z + X * Y);
		const double YawX = 1.0 - 2.0 * (Y * Y + Z * Z);
		const double RadToDeg = 180.0 / UE_PI;
		const double SingularityThreshold = 0.4999995;

		double OutPitch = 0.0;
		double OutYaw = 0.0;
		double OutRoll = 0.0;

		if (SingularityTest < -SingularityThreshold)
		{
			OutPitch = -90.0;
			OutYaw = std::atan2(YawY, YawX) * RadToDeg;
			OutRoll = -OutYaw - (2.0 * std::atan2(X, W) * RadToDeg);
		}
		else if (SingularityTest > SingularityThreshold)
		{
			OutPitch = 90.0;
			OutYaw = std::atan2(YawY, YawX) * RadToDeg;
			OutRoll = OutYaw - (2.0 * std::atan2(X, W) * RadToDeg);
		}
		else
		{
			OutPitch = std::asin(std::clamp(2.0 * SingularityTest, -1.0, 1.0)) * RadToDeg;
			OutYaw = std::atan2(YawY, YawX) * RadToDeg;
			OutRoll = std::atan2(-2.0 * (W * X + Y * Z), 1.0 - 2.0 * (X * X + Y * Y)) * RadToDeg;
		}
		return FRotator(OutPitch, OutYaw, OutRoll);
	}
};

inline FQuat FRotator::Quaternion() const
{
	// Exact UE5 TRotator<double>::Quaternion() formula
	const double HalfRad = (UE_PI / 180.0) * 0.5;
	const double SP = std::sin(Pitch * HalfRad);
	const double CP = std::cos(Pitch * HalfRad);
	const double SY = std::sin(Yaw * HalfRad);
	const double CY = std::cos(Yaw * HalfRad);
	const double SR = std::sin(Roll * HalfRad);
	const double CR = std::cos(Roll * HalfRad);

	return FQuat(
		CR * SP * SY - SR * CP * CY,
		-CR * SP * CY - SR * CP * SY,
		CR * CP * SY - SR * SP * CY,
		CR * CP * CY + SR * SP * SY).GetNormalized();
}

struct FTransform
{
	FQuat Rotation;
	FVector Translation;

	FTransform() = default;
	FTransform(const FRotator& InRot, const FVector& InTrans)
		: Rotation(InRot.Quaternion()), Translation(InTrans) {}
	FTransform(const FQuat& InQuat, const FVector& InTrans)
		: Rotation(InQuat.GetNormalized()), Translation(InTrans) {}

	FVector TransformPosition(const FVector& LocalPos) const
	{
		return Translation + Rotation.RotateVector(LocalPos);
	}

	FVector InverseTransformPosition(const FVector& WorldPos) const
	{
		return Rotation.UnrotateVector(WorldPos - Translation);
	}

	FQuat TransformRotation(const FQuat& LocalRot) const
	{
		return (Rotation * LocalRot).GetNormalized();
	}

	// Exact UE5 FTransform::operator*(Other): applies *this first, then Other (Local * Parent = World).
	FTransform operator*(const FTransform& Other) const
	{
		return FTransform(
			(Other.Rotation * Rotation).GetNormalized(),
			Other.Translation + Other.Rotation.RotateVector(Translation));
	}
};
"""

AUTOMATION_SHIM_HEADER = r"""#pragma once
#include "CoreMinimal.h"
#include <cstdio>

namespace EAutomationTestFlags
{
	inline constexpr uint32 EditorContext = 1u;
	inline constexpr uint32 ProductFilter = 2u;
}

class FAutomationTestBase
{
public:
	int32 TotalChecks = 0;
	int32 Failures = 0;

	virtual ~FAutomationTestBase() = default;
	virtual bool RunTest(const FString& Parameters) = 0;

	bool TestTrue(const char* What, bool bCond)
	{
		++TotalChecks;
		if (!bCond)
		{
			++Failures;
			std::fprintf(stderr, "[FAIL] TestTrue: %s\n", What);
		}
		return bCond;
	}

	bool TestFalse(const char* What, bool bCond)
	{
		++TotalChecks;
		if (bCond)
		{
			++Failures;
			std::fprintf(stderr, "[FAIL] TestFalse: %s\n", What);
		}
		return !bCond;
	}

	template <typename A, typename B>
	bool TestEqual(const char* What, const A& Actual, const B& Expected)
	{
		++TotalChecks;
		if (!(Actual == static_cast<A>(Expected)))
		{
			++Failures;
			std::fprintf(stderr, "[FAIL] TestEqual: %s\n", What);
			return false;
		}
		return true;
	}
};

#define IMPLEMENT_SIMPLE_AUTOMATION_TEST(TClass, PrettyName, TFlags) \
	class TClass : public FAutomationTestBase \
	{ \
	public: \
		virtual bool RunTest(const FString& Parameters) override; \
	}; \
	FAutomationTestBase* CreateSpaceShipErgonomicAnimTestInstance() { return new TClass(); }
"""

RUNNER_MAIN_CPP = r"""#include "Misc/AutomationTest.h"
#include <cstdio>

FAutomationTestBase* CreateSpaceShipErgonomicAnimTestInstance();

int main()
{
	FAutomationTestBase* Test = CreateSpaceShipErgonomicAnimTestInstance();
	const bool bOk = Test->RunTest(FString(""));
	std::printf("CHECKS=%d FAILURES=%d OK=%d\n", Test->TotalChecks, Test->Failures, bOk ? 1 : 0);
	const int ExitCode = (bOk && Test->Failures == 0 && Test->TotalChecks > 0) ? 0 : 1;
	delete Test;
	return ExitCode;
}
"""


class TestShipErgonomicAnimGate(unittest.TestCase):
    hdr: str
    cpp: str
    test_cpp: str
    ergo: dict
    combat: dict
    ship_cpp: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.hdr = ANIM_H.read_text(encoding="utf-8")
        cls.cpp = ANIM_CPP.read_text(encoding="utf-8")
        cls.test_cpp = ANIM_TEST_CPP.read_text(encoding="utf-8")
        cls.ergo = json.loads(ERGONOMIC_JSON.read_text(encoding="utf-8"))
        cls.combat = json.loads(COMBAT_JSON.read_text(encoding="utf-8"))
        cls.ship_cpp = SPACE_SHIP_CPP.read_text(encoding="utf-8")

    def test_1_files_exist_balanced_syntax_and_iwyu(self) -> None:
        """All 3 C++ files exist with balanced delimiters, clean IWYU includes, and zero banned patterns."""
        for path, text in ((ANIM_H, self.hdr), (ANIM_CPP, self.cpp), (ANIM_TEST_CPP, self.test_cpp)):
            self.assertGreater(len(text), 1000, f"{path.name} unexpectedly short")
            stripped = strip_cpp_comments_and_strings(text)
            self.assertEqual(stripped.count("{"), stripped.count("}"), f"Unbalanced {{ }} in {path.name}")
            self.assertEqual(stripped.count("("), stripped.count(")"), f"Unbalanced ( ) in {path.name}")
            self.assertEqual(stripped.count("["), stripped.count("]"), f"Unbalanced [ ] in {path.name}")
            self.assertNotIn("FMath::Hypot", text, f"Forbidden FMath::Hypot in {path.name}")
            self.assertNotIn("sizeof(", text, f"Prefer UE_ARRAY_COUNT over raw sizeof() in {path.name}")

        self.assertTrue(self.hdr.lstrip().startswith("#pragma once"))
        hdr_includes = re.findall(r'^#include\s+"([^"]+)"', self.hdr, re.M)
        self.assertEqual(hdr_includes[0], "CoreMinimal.h")
        self.assertEqual(hdr_includes[-1], "SpaceShipErgonomicAnim.generated.h")

        cpp_includes = re.findall(r'^#include\s+"([^"]+)"', self.cpp, re.M)
        self.assertEqual(cpp_includes[0], "SpaceShipErgonomicAnim.h", "IWYU requires matching header first")

    def test_2_ue58_uht_safety(self) -> None:
        """Every UENUM uses : uint8 and every USTRUCT has GENERATED_BODY() with UHT-safe UPROPERTY types."""
        enums = list(re.finditer(r"UENUM\([^\)]*\)\s*enum\s+class\s+(\w+)\s*:\s*(\w+)", self.hdr))
        self.assertGreaterEqual(len(enums), 2)
        for m in enums:
            self.assertEqual(m.group(2), "uint8", f"UENUM {m.group(1)} must use : uint8")

        ustructs = re.findall(
            r"USTRUCT\([^\)]*\)\s*struct\s+(?:SPACEGAME_API\s+)?(\w+)\s*\{(.*?)\n\};",
            self.hdr,
            re.S,
        )
        self.assertGreaterEqual(len(ustructs), 3)
        for name, body in ustructs:
            self.assertIn("GENERATED_BODY()", body, f"USTRUCT {name} missing GENERATED_BODY()")
            for prop in re.finditer(r"UPROPERTY\([^\)]*\)\s*([^\n;]+);", body):
                decl = prop.group(1)
                for forbidden in ("uint32", "size_t", "TFunction", "std::"):
                    self.assertNotIn(forbidden, decl, f"UHT-unsafe UPROPERTY `{forbidden}` in {name}: {decl}")

    def test_3_ergonomic_standards_json_millimeter_parity(self) -> None:
        """Every C++ constant matches ergonomic_standards.json, combat_cover_and_weapon_stances.json, and SpaceShip.cpp."""
        pilot = self.ergo["archetypes"]["ship_pilot_hotas"]
        pm = pilot["canonical_metrics"]
        turret = pilot["secondary_ship_stations"]["turret_gunner"]
        eng_seated = pilot["secondary_ship_stations"]["engineering_console"]
        bunk = self.ergo["archetypes"]["bed_and_crew_bunk"]["canonical_metrics"]
        stand = self.ergo["archetypes"]["standing_console_intercom_workbench"]["canonical_metrics"]
        chair = self.ergo["archetypes"]["seated_dining_office_booth"]["canonical_metrics"]
        hotas_recipe = self.combat["ship_seated_combat_controls"]["sit_pilot_helm"]["dual_hand_ik_recipe"]
        eng_recipe = self.combat["ship_seated_combat_controls"]["sit_engineering_chair"]["dual_hand_ik_recipe"]

        # Confirm all 8 V7 ships share this single invariant standard.
        self.assertEqual(tuple(sorted(pilot["applies_to_v7_ships"])), EXPECTED_8_V7_SHIPS)

        # Pilot seat & HOTAS parity
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "SeatPanZCm"), pm["seat_pan_z_m"] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "SeatRakeDeg"), pm["backrest_rake_deg"], places=2)
        self.assertAlmostEqual(
            parse_inline_constexpr_float(self.hdr, "HotasStickForwardReachCm"),
            pm["hotas_pedestal_forward_offset_m"] * 100.0,
            places=2,
        )
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "PilotEyeXCm"), pm["pilot_eye_from_deck_m"][0] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "PilotEyeZCm"), pm["pilot_eye_from_deck_m"][2] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "LeftThrottleNeutralXCm"), pm["left_throttle_grip_from_deck_m"][0] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "LeftThrottleNeutralYCm"), pm["left_throttle_grip_from_deck_m"][1] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "LeftThrottleNeutralZCm"), pm["left_throttle_grip_from_deck_m"][2] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "RightStickNeutralXCm"), pm["right_flight_stick_grip_from_deck_m"][0] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "RightStickNeutralYCm"), pm["right_flight_stick_grip_from_deck_m"][1] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "RightStickNeutralZCm"), pm["right_flight_stick_grip_from_deck_m"][2] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "FootPedalCenterXCm"), pm["footrest_or_pedal_from_deck_m"][0] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "FootPedalCenterZCm"), pm["footrest_or_pedal_from_deck_m"][2] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "HotasStickMaxPitchDeg"), hotas_recipe["stick_pitch_deg"][1], places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "HotasStickMaxRollDeg"), hotas_recipe["stick_roll_deg"][1], places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "HotasThrottleTravelCm"), hotas_recipe["throttle_travel_m"] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "BankTorsoCounterLeanDeg"), hotas_recipe["bank_torso_counter_lean_deg"], places=2)

        # Cockpit MFD offsets match live ASpaceShip::BuildCockpitMfds() in SpaceShip.cpp
        mfd_m = re.search(
            r"MfdPosLocalCm\s*=\s*HelmEyeLocalCm\s*\+\s*FVector\s*\(\s*([+-]?[0-9.]+)f?\s*,\s*SideSign\s*\*\s*([+-]?[0-9.]+)f?\s*,\s*([+-]?[0-9.]+)f?\s*\)",
            self.ship_cpp,
        )
        self.assertIsNotNone(mfd_m, "Could not parse MfdPosLocalCm in SpaceShip.cpp")
        assert mfd_m is not None
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "MfdOffsetFromEyeXCm"), float(mfd_m.group(1)), places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "MfdOffsetFromEyeSideYCm"), float(mfd_m.group(2)), places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "MfdOffsetFromEyeZCm"), float(mfd_m.group(3)), places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "OverheadToggleXCm"), eng_recipe["overhead_breaker_offset_local_m"][0] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "OverheadToggleYCm"), eng_recipe["overhead_breaker_offset_local_m"][1] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "OverheadToggleZCm"), eng_recipe["overhead_breaker_offset_local_m"][2] * 100.0, places=2)

        # Turret, Engineering, Chair & Bunk parity
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "TurretLeftGripXCm"), turret["left_grip_from_deck_m"][0] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "TurretLeftGripYCm"), turret["left_grip_from_deck_m"][1] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "TurretLeftGripZCm"), turret["left_grip_from_deck_m"][2] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "TurretLookEyeZCm"), turret["look_at_eye_z_m"] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "EngineeringSeatedHandXCm"), eng_seated["right_hand_from_deck_m"][0] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "EngineeringSeatedHandZCm"), eng_seated["right_hand_from_deck_m"][2] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "StandingConsoleControlDeckZCm"), stand["standing_console_control_deck_z_m"] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "StandingConsoleSlopeDeg"), stand["sloped_console_face_angle_deg"], places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "StandingConsoleScreenZCm"), stand["standing_holo_kiosk_screen_z_m"] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "StandardChairSeatPanZCm"), chair["seat_pan_z_m"] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "StandardChairBackrestRakeDeg"), chair["backrest_rake_deg"], places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "BunkMattressTopZCm"), bunk["mattress_surface_z_m"] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "BunkPillowHeadOffsetCm"), bunk["pillow_head_offset_along_bed_m"] * 100.0, places=2)
        self.assertAlmostEqual(parse_inline_constexpr_float(self.hdr, "BunkPillowTopZCm"), bunk["pillow_top_z_m"] * 100.0, places=2)

    def test_4_api_contract_completeness(self) -> None:
        """All required enums, structs, fields, and solver methods exist."""
        self.assertEqual(
            parse_cpp_enum(self.hdr, "ESpaceShipStationAnimMode"),
            [
                "None",
                "PilotHotas",
                "CopilotMfdOps",
                "TurretGunnerConsole",
                "EngineeringStandConsole",
                "BunkSleep",
                "ZeroGEvaFloat",
                "BoardingLadderClimb",
            ],
        )
        grip_vals = parse_cpp_enum(self.hdr, "ESpaceErgonomicFingerGripPreset")
        for req_grip in ("HotasTriggerGrip", "ThrottlePalmGrip", "MfdIndexPoint", "RelaxedSleep", "LadderRungGrip"):
            self.assertIn(req_grip, grip_vals)

        for sym in (
            "struct SPACEGAME_API FSpacePilotFlightInputs",
            "struct SPACEGAME_API FSpaceShipErgonomicPoseTarget",
            "class SPACEGAME_API FSpaceShipErgonomicSolver",
            "bReachingMfdLeft",
            "bReachingMfdRight",
            "bReachingOverhead",
            "TurretAimYawDeg",
            "TurretAimPitchDeg",
            "EvaLinearVelCmS",
            "EvaAngularVelDegS",
            "PelvisLocationLocalCm",
            "PelvisRotationLocal",
            "RightHandTarget",
            "LeftHandTarget",
            "LeftFootTarget",
            "RightFootTarget",
            "HeadLookTarget",
            "SpineBreathPitchDeg",
            "ZeroGLimbFloatPhase",
            "FingerGripPreset",
            "ComputeStationWorldTargets",
        ):
            self.assertIn(sym, self.hdr, f"Missing required symbol `{sym}` in SpaceShipErgonomicAnim.h")

        self.assertIn("IMPLEMENT_SIMPLE_AUTOMATION_TEST", self.test_cpp)
        self.assertIn("FSpaceShipErgonomicAnimTest", self.test_cpp)

    def test_5_native_clang_werror_compile_and_execute_automation_suite(self) -> None:
        """Compiles SpaceShipErgonomicAnim.cpp + SpaceShipErgonomicAnimTest.cpp with clang++ -Werror -Wshadow and runs RunTest()."""
        clang = shutil.which("clang++")
        self.assertIsNotNone(clang, "clang++ must be installed to execute native C++20 -Werror verification")
        assert clang is not None

        with tempfile.TemporaryDirectory(prefix="space_ship_ergo_clang_") as tmpdir_str:
            tmp = Path(tmpdir_str)
            (tmp / "CoreMinimal.h").write_text(UE_SHIM_HEADER, encoding="utf-8")
            (tmp / "SpaceShipErgonomicAnim.generated.h").write_text("#pragma once\n", encoding="utf-8")
            (tmp / "Misc").mkdir()
            (tmp / "Misc" / "AutomationTest.h").write_text(AUTOMATION_SHIM_HEADER, encoding="utf-8")
            main_cpp = tmp / "main.cpp"
            main_cpp.write_text(RUNNER_MAIN_CPP, encoding="utf-8")
            out_bin = tmp / "space_ship_ergonomic_anim_test_bin"

            cmd = [
                clang,
                "-std=c++20",
                "-DWITH_DEV_AUTOMATION_TESTS=1",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-Wshadow",
                "-Wswitch",
                "-Wunused-parameter",
                "-Wunused-variable",
                "-Wsign-conversion",
                f"-I{tmp}",
                f"-I{REPO_ROOT / 'Source' / 'SpaceGame' / 'Public'}",
                str(ANIM_CPP),
                str(ANIM_TEST_CPP),
                str(main_cpp),
                "-o",
                str(out_bin),
            ]
            compile_res = subprocess.run(cmd, capture_output=True, text=True, check=False)
            self.assertEqual(
                compile_res.returncode,
                0,
                f"clang++ -Werror compile failed!\nSTDOUT:\n{compile_res.stdout}\nSTDERR:\n{compile_res.stderr}",
            )

            run_res = subprocess.run([str(out_bin)], capture_output=True, text=True, check=False)
            self.assertEqual(
                run_res.returncode,
                0,
                f"FSpaceShipErgonomicAnimTest::RunTest failed!\nSTDOUT:\n{run_res.stdout}\nSTDERR:\n{run_res.stderr}",
            )
            self.assertIn("FAILURES=0 OK=1", run_res.stdout)
            m = re.search(r"CHECKS=(\d+)", run_res.stdout)
            self.assertIsNotNone(m, f"Expected CHECKS count in stdout, got: {run_res.stdout}")
            assert m is not None
            self.assertGreaterEqual(int(m.group(1)), 150, f"Expected >= 150 live C++ assertions, got {m.group(1)}")


if __name__ == "__main__":
    unittest.main()
