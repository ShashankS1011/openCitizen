#include "SpaceArcadePrints.h"

#include "SpacePaint.h"

// Printed in the side panel of the existing inventory menu. Keep all
// captions inside the paper at the menu's different UI scales.
namespace ArcadePrints
{
	using Tone=FLinearColor;
	static const Tone Paper(.91f,.792f,.566f);
	static const Tone Ink(.018f,.051f,.097f);
	static const Tone Black(.009f,.026f,.052f);
	static const Tone Blush(.726f,.12f,.059f);
	static const Tone Gold(.948f,.512f,.136f);
	static const Tone Sky(.094f,.597f,.722f);
	static const Tone Leaf(.303f,.543f,.241f);

	struct FProofSheet
	{
		const FSpacePaint& P;
		float Left,Top,S;

		void Type(const FString& Words,float X,float Y,float Size,const Tone& C,bool bHeavy=false,
			float Max=408.f,FSpacePaint::EAlign Edge=FSpacePaint::Centre) const
		{
			const auto Style=bHeavy ? FSpacePaint::Bold : FSpacePaint::Regular;
			const float Width=P.Measure(Words,Size*S,Style);
			const float H=Size*S*FMath::Min(1.f,Max*S/FMath::Max(1.f,Width));
			P.Text(Words,Left+X*S,Top+Y*S,H,C,Edge,Style);
		}
		void Box(float X,float Y,float Width,float Height,const Tone& C) const
		{
			P.Rect(Left+X*S,Top+Y*S,Width*S,Height*S,C);
		}
		void Rule(float X,float Y,float U,float V,float Weight,const Tone& C) const
		{
			P.Line(Left+X*S,Top+Y*S,Left+U*S,Top+V*S,C,Weight*S);
		}
		void Frame(float X,float Y,float W,float H,float Weight,const Tone& C) const
		{
			P.Frame(Left+X*S,Top+Y*S,W*S,H*S,C,Weight*S);
		}
		void InkDot(float X,float Y,float Radius,const Tone& C) const
		{
			P.Disc(Left+X*S,Top+Y*S,Radius*S,C);
		}
		void Border() const
		{
			Box(0,0,468,536,Paper);
			Frame(9,9,450,518,1.7f,Ink);
			Frame(15,15,438,506,.9f,Ink);
			for (float X : {15.f,453.f})
			{
				for (float Y : {15.f,521.f}) { InkDot(X,Y,3.5f,Ink); }
			}
			Box(25,64,418,1.4f,Ink);
			Box(25,451,418,1.4f,Ink);
		}
		void Clock(float X,float Y,float D) const
		{
			Box(X-20*D,Y,40*D,83*D,Paper);
			InkDot(X,Y,32*D,Ink);
			InkDot(X,Y,29*D,Gold);
			InkDot(X,Y,25*D,Paper);
			Rule(X,Y+2*D,X,Y-21*D,4*D,Ink);
			Rule(X,Y,X+13*D,Y+9*D,4*D,Ink);
			InkDot(X,Y,3.1f*D,Blush);
		}
		void Car(float X,float Y,float D,const Tone& Paint) const
		{
			Box(X-41*D,Y-15*D,82*D,32*D,Paper);
			Box(X-39*D,Y+9*D,78*D,6*D,Paint);
			for (float I : {-1.f,.0f,1.f})
			{
				Box(X+24*D*I-10*D,Y-11*D,20*D,15*D,Ink);
				if (I!=.0f) { Rule(X+24*D*I,Y-15*D,X+24*D*I,Y-27*D,3*D,Paper); }
			}
		}
		void Cuttings() const
		{
			// The press maker's old landing lamp became a greenhouse. Five
			// cuttings lean out of it as they do on the first-floor sign.
			InkDot(191,163,63,Black);
			InkDot(191,163,56,Blush);
			InkDot(191,163,50,Gold);
			InkDot(191,163,43,Paper);
			for (int32 J=-2;J<=2;++J)
			{
				const float X=191+27*J;
				const float Y=119+9*J*J;
				Rule(191+J*18,195,X,Y,3,Ink);
				for (int32 N=0;N<4;++N)
				{
					const float DX=N%2==1 ? 15 : -15;
					const float A=X-1.45f*J*N,B=Y+10*N;
					Rule(A,B,A+DX,B-15,12,N%2==1 ? Leaf : Ink);
					Rule(A,B,A+DX,B-15,1.37f,N%2==1 ? Ink : Leaf);
				}
			}
			Box(131,187,120,7,Paper);
			Box(134,194,114,28,Blush);
			for (float X : {143.f,229.f}) { Box(X,194,6,28,Gold); }
		}
		void Picture(int32 I) const
		{
			static const Tone Background[]={Tone(.043f,.193f,.32f),Tone(.395f,.037f,.067f),Tone(.142f,.221f,.096f),
				Tone(.026f,.146f,.102f),Tone(.035f,.063f,.157f),Tone(.043f,.193f,.32f),Tone(.043f,.088f,.164f)};
			static const Tone Sun[]={Gold,Paper,Blush,Gold,Sky,Blush,Gold};
			const bool Panorama=I==6;
			const Tone& Back=Background[I];
			const Tone& Tint=Sun[I];
			Frame(27,79,414,203,1.1f,Ink);
			Box(32,84,404,193,Back);
			InkDot(Panorama ? 333 : I==3 ? 332 : 331-21*I,152,I==3 ? 36 : 53,Tint);
			for (int32 J=0;J<5;++J) { Box(43,162-11*J,369,3,Back); }
			if (I==0 || Panorama) { Clock(141,148,Panorama ? .813f : 1.f); }
			if (I==1)
			{
				for (int32 N=0;N<8;++N)
				{
					const float R=N*.78539816f;
					const float DX=FMath::Cos(R),DY=FMath::Sin(R);
					Rule(310+7*DX,152+7*DY,310+41*DX,152+41*DY,17.f,Blush);
					Rule(310+9*DX,152+9*DY,310+41*DX+7*DY,152+41*DY-7*DX,1.2f,Gold);
				}
				InkDot(310,152,11,Gold);
				for (int32 N=0;N<4;++N)
				{
					const float X=67+37*N;
					const float Y=119+4*N;
					Rule(X-13,Y-9,X,Y,4,Paper); Rule(X,Y,X+13,Y-9,4,Paper);
				}
			}
			if (I==3) { Cuttings(); }
			if (I==2)
			{
				for (int32 J=0;J<5;++J)
				{
					const float X=82+37*J,Y=136+15*FMath::Sin(J*1.245f);
					Rule(X,Y-8,X,213,2.4f,Paper);
					Rule(X,Y-19,X,Y,5.f,Gold);
					for (int32 N=0;N<4;++N)
					{
						const float A=X+(N%2 ? 14 : -14),B=Y+13*N-14;
						Rule(X,Y+13*N,A,B,8,Gold);
						Rule(A,B,A+(N%2 ? 3 : -3),B-11,1.8f,Gold);
					}
				}
			}
			if (I==4)
			{
				for (int32 J=-1;J<2;++J)
				{
					const float X=234+124*J;
					Rule(X,211,X,167,9,Paper);
					for (float N : {-1.f,1.f})
					{
						Rule(X,167,X+N*26,139,9,Paper); Rule(X+N*26,139,X+N*23,120,8,Paper);
					}
				}
			}
			if (Panorama)
			{
				// Solve all six plates and the last train passes the studios
				// lit up in the colours of their six workshop windows.
				for (int32 J=0;J<6;++J)
				{
					const float X=55+J*63, Y=189-11*(J%3);
					Box(X,Y-17,49,77,Background[J]);
					Box(X+20,Y-23,9,6,Ink);
					if (J!=1 && J!=4) { Box(X+23,Y-43,2,21,Paper); }
					for (int32 N=0;N<4;++N) { Box(X+3+11*N,Y-12,8,17,Sun[J]); }
				}
			}
			if (I==5 || Panorama)
			{
				const float Y=Panorama ? 113 : 132;
				Rule(32,Y-10,436,Y+6,3,Gold);
				Car(286,Y+25,1.f,Blush);
				Box(248,Y+20,5,5,Gold);
				Box(320,Y+20,5,5,Gold);
				Rule(255,Y+45,304,Y+47,1.15f,Gold);
			}
			if (Panorama)
			{
				for (int32 N=0;N<13;++N)
				{
					const float X=53+(N*73)%341;
					const float Y=93+(N*23)%69;
					InkDot(X,Y,1.8f,Paper);
				}
			}
			// The buildings correspond to the relief above the stair.
			for (int32 J=0;J<16;++J)
			{
				const float X=49+24.6f*J;
				const float R=FMath::Sin(J*.804f-I*1.04f);
				const float H=22.f+43.f*R*R*R*R;
				Box(X-11,231-H,22,H,Black);
				if (J%3==1) { Box(X-7,223-H,14,13,Black); }
				for (int32 N=0;N<J%3;++N) { Box(X-7,236-H+N*6,14,2.4f,Tint); }
			}
			Box(32,231,404,46,Ink);
			for (int32 N=0;N<5;++N)
			{
				Box(237+30*FMath::Sin(static_cast<float>(N)),239+7*N,81-8*N,2.2f,Gold);
				if (Panorama) { Box(111+16*FMath::Cos(static_cast<float>(N)),238+7*N,56-7*N,1.5f,Paper); }
			}
		}
	};


	void Draw(const FSpacePaint& Paint,float X,float Y,float W,float H,const FSpaceArcadeCard& Card,
		int32 Piece,bool bPreview,bool bSmudge)
	{
		const bool Finale=Piece==FSpaceArcadeCard::Shops;
		if (W<=1.f || H<=1.f || (Finale ? Card.Plates()!=6 : !FSpaceArcadeCard::Valid(Piece))) { return; }
		const float S=FMath::Min(W/468.f,H/536.f);
		const FProofSheet Sheet{Paint,X+(W-468.f*S)*.5f,Y+(H-536.f*S)*.5f,S};
		Sheet.Border();
		Sheet.Type(TEXT("MERIDIAN    /    MAKERS' BOOK"),34,30,19,Ink,true,309,FSpacePaint::Left);
		Sheet.Type(FString::Printf(TEXT("%d / 6"),Card.Plates()),433,30,19,Ink,true,69,FSpacePaint::Right);
		const bool Filed=Finale || Card.Printed(Piece);
		if (Filed)
		{
			Sheet.Picture(Piece);
		}
		else
		{
			Sheet.Frame(27,79,414,203,1.1f,Ink);
			Sheet.Box(33,85,402,191,Ink);
			for (int32 I=0;I<12;++I)
			{
				Sheet.Box(54+29*I,106,13,3,Paper);
				Sheet.Box(80+29*I,252,13,3,Paper);
			}
			Sheet.InkDot(234,181,62,Paper);
			Sheet.InkDot(234,181,57,Ink);
			Sheet.InkDot(234,181,49,Paper);
			Sheet.Type(FString::Printf(TEXT("%02d"),1+Piece),234,152,46,Ink,true);
			if (bSmudge)
			{
				Sheet.Rule(181,227,287,135,8.f,Blush);
				Sheet.InkDot(202,206,9.f,Blush);
			}
		}
		if (Finale)
		{
			Sheet.Type(TEXT("After Last Call"),234,297,31,Ink,true);
			Sheet.Type(TEXT("On the first night the lines ran all the way"),234,349,19,Ink);
			Sheet.Type(TEXT("to the sea, the merchants turned out to see"),234,371,19,Ink);
			Sheet.Type(TEXT("the lights go by. All six presses stayed open"),234,393,19,Ink);
			Sheet.Type(TEXT("until the last car came home."),234,415,19,Ink);
		}
		else
		{
			const auto& Entry=Plate[Piece];
			Sheet.Type(Entry.Title,234,297,31,Ink,true);
			if (Filed)
			{
				for (int32 Line=0;Line<4;++Line) { Sheet.Type(Entry.Lines[Line],234,349+22*Line,19,Ink); }
			}
			else if (bPreview)
			{
				Sheet.Type(bSmudge ? TEXT("Wrong die. The paper tore.") : TEXT("The plate is ready."),234,349,21,bSmudge ? Blush : Ink,true);
				Sheet.Type(Entry.Hint,234,379,19,Ink);
				Sheet.Type(TEXT("Match the die to the object beside the press."),234,408,18,Ink);
			}
			else
			{
				Sheet.Type(Entry.Shop,234,349,21,Ink,true);
				Sheet.Type(TEXT("Go up one flight and look for the same"),234,382,19,Ink);
				Sheet.Type(TEXT("shop colour. Find the press by the window."),234,405,19,Ink);
			}
		}
		for (int32 J=0;J<6;++J)
		{
			const float U=74+64*J;
			const bool Set=Card.Printed(J);
			Sheet.InkDot(U,486,21,Set ? Ink : Tone(.619f,.542f,.344f));
			Sheet.InkDot(U,486,18,Set ? Blush : Paper);
			Sheet.Type(FString::FromInt(J+1),U,474,18,Set ? Paper : Ink,true);
			if (J==Piece) { Sheet.Box(U-21,511,42,2.6f,Ink); }
		}
	}
}
