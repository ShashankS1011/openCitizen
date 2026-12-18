#include "SpaceFlightReplay.h"

#include <algorithm>
#include <utility>

namespace spaceflight::course
{
	Pose Pose::Between(const Pose& Next, double Fraction) const
	{
		if (Fraction<=0.) { return *this; }
		if (Fraction>=1.) { return Next; }
		const Vec3d Nose = Forward + (Next.Forward-Forward)*Fraction;
		const Vec3d Roof = Up + (Next.Up-Up)*Fraction;
		const Vec3d Right = cross(Roof,Nose);
		const Vec3d Centre = PositionM+(Next.PositionM-PositionM)*Fraction;
		// A very long, decimated lap can contain opposing samples. Keep
		// one complete attitude instead of normalising a zero vector.
		if (dot(Right,Right)<1.e-8)
		{
			const auto& Close = Fraction<.5 ? *this : Next;
			return {Centre,Close.Forward,Close.Up};
		}
		return {Centre,normalized(Nose),normalized(cross(Nose,Right))};
	}

	void Tape::Clear()
	{
		Duration = Score = .0;
		StepSec = .05;
		Samples.clear();
		for (double& Value : Split) { Value=0.; }
	}

	void Tape::Begin(const Pose& Start)
	{
		Clear();
		Samples.reserve(Capacity);
		Samples.push_back(Start);
		Tail=Start;
	}

	void Tape::Append(const Pose& End, const double AtSec)
	{
		if (Samples.empty() || Complete() || AtSec<=Duration) { return; }
		while (Frames()*StepSec<=AtSec)
		{
			if (Frames()==Capacity)
			{
				// Keep key 0 and every second sample. The last index is
				// even, so this also retains the newest full keyframe.
				for (int I=1; I<=Capacity/2; ++I) { Samples[I]=Samples[I*2]; }
				Samples.resize(Capacity/2+1);
				StepSec*=2.;
				continue;
			}
			const double Time = Frames()*StepSec;
			Samples.push_back(Tail.Between(End,(Time-Duration)/(AtSec-Duration)));
		}
		Tail = End;
		Duration = AtSec;
	}

	Pose Tape::Read(double TimeSec) const
	{
		if (Samples.empty()) { return {}; }
		if (TimeSec<=.0) { return Samples.front(); }
		if (TimeSec>=Duration) { return Tail; }
		const int Index=std::min(Frames()-1,static_cast<int>(TimeSec/StepSec));
		const double Start=Index*StepSec;
		if (Index+1<Frames()) { return Samples[Index].Between(Samples[Index+1],(TimeSec-Start)/StepSec); }
		return Duration>Start ? Samples.back().Between(Tail,(TimeSec-Start)/(Duration-Start)) : Tail;
	}

	void Replay::Stage(const Pose& Here)
	{
		if (Current.Complete() && (!Best.Complete() || Current.Score<Best.Score))
		{
			std::swap(Best,Current);
			if (Source!=Trace::Off) { Source=Trace::Personal; }
		}
		Current.Clear();
		Before=Here;
	}

	void Replay::Tick(const double Dt, const Lap& Clock, Event Passed, const Pose& Here)
	{
		if (Dt<=0. || Current.Complete()) { return; }
		if (Clock.Ready()) { Before=Here; return; }
		if (Current.Frames()==0)
		{
			// A gate crossing usually falls between two rendered frames.
			// Retain the fraction of the start frame after the timing line.
			Current.Begin(Before.Between(Here,1.-Clock.TimeSec/Dt));
		}
		const double Used = (Clock.TimeSec-Current.Duration)/Dt;
		Current.Append(Clock.Complete() ? Before.Between(Here,Used) : Here,Clock.TimeSec);
		if (Passed!=Event::None && Clock.Next>1)
		{
			Current.Split[Clock.Next-1]=Clock.SplitSec;
		}
		if (Clock.Complete()) { Current.Score=Clock.Score(); }
		Before=Here;
	}

	void Replay::NextTrace()
	{
		if (Source==Trace::Off) { Source=Trace::Pace; }
		else if (Source==Trace::Pace && Best.Complete()) { Source=Trace::Personal; }
		else { Source=Trace::Off; }
	}

	void Replay::NextAid()
	{
		Aid = Aid==Guidance::Coach ? Guidance::Line : Aid==Guidance::Line ? Guidance::Gates : Guidance::Coach;
	}

	bool Replay::Pilot(const Lap& Clock, const Track& Route, Pose& Out) const
	{
		if (Clock.Ready() || Clock.Complete() || Clock.Returning || Source==Trace::Off) { return false; }
		if (Source==Trace::Personal)
		{
			if (!Best.Complete() || Clock.TimeSec>=Best.Duration) { return false; }
			Out = Best.Read(Clock.TimeSec);
			return true;
		}
		if (Clock.Rival.TimeSec>=Route.Time()) { return false; }
		Out={Clock.Rival.PositionM,Clock.Rival.Craft.Forward,Clock.Rival.Craft.Up};
		return true;
	}

	double Replay::Behind(const Lap& Clock) const
	{
		if (Clock.Next<=1) { return 0.; }
		return Clock.SplitSec-(Source==Trace::Personal ? Best.Split[Clock.Next-1] : 0.);
	}

	Corner ApproachCorner(const Track& Route, const Lap& Clock, const Vec3d& VelocityMps, const double GovernedMps,
		const double EnginePips, const double EnginePower)
	{
		if (Clock.Complete()) { return {}; }
		const Gate& GateAhead=Route.Rings[Clock.Next];
		Corner Out;
		Out.RemainingM = std::max(.0,dot(GateAhead.CenterM-Clock.LastM, GateAhead.Forward));
		Out.ClosingMps = std::max(.0,dot(VelocityMps,GateAhead.Forward));
		Out.TargetMps = std::min(GateAhead.VelocityMps,std::max(0.,GovernedMps));
		if (Clock.Returning) { Out.Call=Advice::Rejoin; return Out; }
		const double Speed=length(VelocityMps);
		if (Speed<Out.TargetMps*1.09+3. || Out.ClosingMps<.42*Speed) { return Out; }

		// Allow for the forward-axis reverse limit, the reserve under
		// braking and a short pilot reaction. The steering guide can
		// suggest lifting off early, but it never intervenes.
		const double Push = std::max(30.*std::clamp(EnginePower,.0,1.),GovernedMps/1.6)
			*(.8+.1*std::clamp(EnginePips,0.,4.));
		const double Brake=std::max(1.,Push*.78*2.1);
		const double Reaction=Route.Vacuum ? .39 : .33;
		const double Time=(Speed-Out.TargetMps)/Brake;
		Out.BrakeM=Out.ClosingMps*(Reaction+Time*.5*(1.+Out.TargetMps/Speed));
		if (Out.RemainingM<Out.BrakeM && Speed>Out.TargetMps*1.22+5.) { Out.Call=Advice::Brake; }
		else if (Out.RemainingM<Out.BrakeM+Out.ClosingMps*.92) { Out.Call=Advice::Ease; }
		return Out;
	}
}

