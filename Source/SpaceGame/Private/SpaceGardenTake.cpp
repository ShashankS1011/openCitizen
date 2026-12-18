#include "SpaceCapitalTake.h"

#include "Components/StaticMeshComponent.h"
#include "SpaceSite.h"

// Same physical floor, step and lift probes as Capital Quay. Distances
// are measured from the old conservatory in Tools/sites/city_gen_v2/winter_garden.
bool FSpaceCapitalTake::BeginGarden(ASpaceSite& City, FVector& Start, FVector& Facing, FString& Note)
{
	constexpr double Pavement=-.39, Street=-.55, Ground=.179, Hall=7.54, Sky=55.82;
	const FQuat Rotation(FVector::UpVector,FMath::DegreesToRadians(6.16));
	const FVector Origin(199.49,339.65,4.);
	auto At=[&](double X,double Y,double Z)
	{
		return City.ToWorld(Origin+Rotation.RotateVector(FVector(X,Y,Z)));
	};
	auto View=[&](FVector P,FVector Look,double Hold,const TCHAR* Shot=TEXT(""),EEvent Event=EEvent::Foot)
	{
		Path.Add({P,Look,Shot,Hold,Event});
	};
	auto Via=[&](double X,double Y,double Z) { View(At(X,Y,Z),FVector::ZeroVector,0.); };
	auto CounterView=[&](double X,double Y,double Z,double ServerY)
	{
		Counter=At(X,ServerY,Z);
		View(At(X,Y,Z),Counter+Up*136.,2.777);
	};
	FVector Reference, Direction;
	if (!City.PlayerSpot(TEXT("garden_tea"),Reference,Direction) || FVector::Dist(At(20.928,5.875,Sky),Reference)>3.)
	{
		Note=TEXT("Winter Garden missing or out of position");
		return false;
	}
	if (Id==178)
	{
		Note=TEXT("Crown Quay footbridge to the Seed Archive");
		View(At(.271,-65.936,.971),At(19.037,-9.,4.633),1.433,TEXT("garden_178_quay.png"));
		Via(.271,-48.418,Pavement);
		Via(4.372,-45.429,Pavement);
		View(At(4.372,-43.671,Pavement),At(8.832,-.21,18.472),1.797,TEXT("garden_178_avenue.png"));
		Via(4.372,-41.21,Pavement);
		Via(4.372,-40.821,Street);
		Via(4.372,-19.95,Street);
		Via(4.372,-19.214,Pavement);
		View(At(4.372,-17.771,Pavement),At(.0,-11.437,2.316),1.287,TEXT("garden_178_hydro.png"));
		Via(1.18,-16.977,Pavement);
		Via(1.18,-16.634,Pavement);
		Via(1.18,-13.761,.52);
		Via(1.18,-12.817,.52);
		View(At(.0,-10.37,.52),At(.0,-2.,2.868),1.364,TEXT("garden_178_ledger.png"));
		CounterView(.0,-4.53,.52,-2.164);
	}
	else if (Id==179)
	{
		Note=TEXT("The flower market");
		View(At(4.372,-17.771,Pavement),At(21.747,-15.348,2.332),1.35,TEXT("garden_179_street.png"));
		Via(6.68,-17.612,Pavement);
		Via(7.68,-18.792,Pavement);
		Via(10.77,-18.794,Pavement);
		Via(15.531,-18.418,Pavement);
		View(At(19.037,-17.834,Pavement),At(23.611,-4.013,3.027),1.289,TEXT("garden_179_market.png"));
		Via(19.037,-16.577,Pavement);
		Via(19.037,-14.886,Ground);
		Via(19.037,-10.659,Ground);
		View(At(19.411,-7.973,Ground),At(22.253,-2.143,2.27),1.513,TEXT("garden_179_stems.png"));
		Via(19.671,-5.917,Ground);
		Via(23.271,-5.917,Ground);
		CounterView(23.271,-4.246,Ground,-2.116);
	}
	else if (Id==180)
	{
		Note=TEXT("Two flights to Canopy Hall");
		View(At(30.,-18.761,Pavement),At(30.,-3.172,4.381),1.413,TEXT("garden_180_landing.png"));
		Via(30.,-16.591,Pavement);
		Via(30.,-14.917,Ground);
		Via(30.,-10.661,Ground);
		View(At(30.,-5.917,Ground),At(35.449,2.071,3.811),1.624,TEXT("garden_180_stairs.png"));
		Via(34.757,-5.917,Ground);
		Via(34.757,-3.921,Ground);
		Via(34.757,3.493,3.8595);
		Via(34.757,4.408,3.8595);
		View(At(37.612,4.408,3.8595),At(37.612,-4.673,9.48),.973,TEXT("garden_180_turn.png"));
		Via(37.612,3.493,3.8595);
		Via(37.612,-3.921,Hall);
		Via(37.612,-5.917,Hall);
		View(At(30.,-5.917,Hall),At(21.983,3.167,9.746),1.985,TEXT("garden_180_hall.png"));
		Via(30.,-2.384,Hall);
		Via(26.528,-2.277,Hall);
		Via(24.221,-1.718,Hall);
		CounterView(24.221,1.814,Hall,3.842);
	}
	else
	{
		Lift=City.Elevators().IndexOfByPredicate([](const auto& C){return C.ShaftId==TEXT("Garden Lift");});
		if (Lift==INDEX_NONE || !City.Elevators()[Lift].CabMesh || !City.Elevators()[Lift].CabMesh->GetStaticMesh()
			|| City.Elevators()[Lift].Stops.Num()!=3)
		{
			Note=TEXT("Garden Lift or cabinet mesh missing");
			return false;
		}
		From=Id==181 ? 1 : 2;
		To=Id==181 ? 2 : 0;
		const double A=Id==181 ? Hall : Sky, B=Id==181 ? Sky : Ground;
		Exit=(At(30.,-2.,A)-At(30.,.0,A)).GetSafeNormal();
		if (Id==181)
		{
			Note=TEXT("Canopy Hall to Sundial Tea");
			View(At(24.221,-1.718,Hall),At(30.,-.94,9.851),1.471,TEXT("garden_181_start.png"));
			Via(26.528,-2.277,Hall);
		}
		else
		{
			Note=TEXT("Glasshouse and sea balcony to Flower Market");
			View(At(30.,-2.384,Sky),At(18.,3.616,58.116),1.56,TEXT("garden_182_court.png"));
			Via(26.333,-1.698,Sky);
			Via(20.928,-.316,Sky);
			View(At(16.03,.0,Sky),At(-6.,1.471,59.679),2.135,TEXT("garden_182_vault.png"));
			Via(8.114,.0,Sky);
			View(At(.0,.0,Sky),At(-5.776,1.471,58.881),1.717,TEXT("garden_182_orrery.png"));
			Via(-1.356,3.659,Sky);
			Via(-4.062,5.977,Sky);
			View(At(-7.551,5.947,Sky),At(-5.776,1.471,58.743),1.593,TEXT("garden_182_pool.png"));
			Via(-10.064,3.491,Sky);
			Via(-10.572,-.071,Sky);
			Via(-8.63,-3.146,Sky);
			Via(-6.291,-4.835,Sky);
			View(At(-6.291,-9.394,Sky),At(61.193,-316.83,35.041),1.417,TEXT("garden_182_sea.png"));
			View(At(-6.291,-11.214,Sky),At(-246.19,-64.578,26.733),2.329,TEXT("garden_182_bay.png"));
			View(At(20.241,-11.214,Sky),At(8.881,-2.992,60.819),1.667,TEXT("garden_182_canopy.png"));
			Via(30.,-11.214,Sky);
			Via(30.,-5.996,Sky);
		}
		// Button midpoint V = .52 + 48/512 on a 46 cm call plate.
		constexpr double Button = 1.426 - .46*(.52 + 48./512. - .5);
		View(At(30.,-3.476,A),At(31.261,-2.004,A+Button),1.073,TEXT(""),EEvent::Call);
		View(At(30.,.0,A),At(30.,-3.061,A+1.361),.708,TEXT(""),EEvent::Ride);
		View(At(30.,.0,B),At(30.,-8.,B+1.69),.587);
		Via(30.,-2.384,B);
		if (Id==181)
		{
			Via(26.333,-1.698,Sky);
			View(At(20.928,-.316,Sky),At(20.928,7.781,Sky+2.591),1.787,TEXT("garden_181_tea.png"));
			Via(20.928,4.866,Sky);
			CounterView(20.928,5.875,Sky,8.131);
		}
		else
		{
			View(At(30.,-5.917,Ground),At(19.121,-6.174,2.312),1.394,TEXT("garden_182_hall.png"));
			Via(30.,-10.661,Ground);
			Via(30.,-14.917,Ground);
			Via(30.,-16.591,Pavement);
			View(At(30.,-18.761,Pavement),At(4.461,-31.257,2.468),1.624);
		}
	}
	Start=Path[0].At;
	Facing=(Path[0].Face-Start-Up*157.).GetSafeNormal();
	Last=Start;
	return true;
}
