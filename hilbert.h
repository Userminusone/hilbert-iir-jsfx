/* Signalsmith's Hilbert IIR: A single-file, dependency-free Hilbert filter.

Copyright (c) 2026 Geraint Luff / Signalsmith Audio Ltd., Joseph Sheasby / Userminusone

Released under 0BSD: BSD Zero Clause License
*/
#ifndef SIGNALSMITH_HILBERT_IIR_H
#define SIGNALSMITH_HILBERT_IIR_H

#include <complex>
#include <array>
#include <vector>

namespace signalsmith { namespace hilbert {

// produced with design.py, this is the modified version from Userminusone's fork
template<typename Sample>
struct HilbertIIRCoeffs {
	static constexpr int order = 14;
	std::array<std::complex<Sample>, order> coeffs{{
		{Sample(0.0027034085095361), Sample(0.0018172397392738)},
		{Sample(-0.0042427835412366), Sample(-0.0121410254311239)},
		{Sample(-0.0119742315785636), Sample(0.0329683921062898)},
		{Sample(0.0701477920924674), Sample(-0.0479285373581862)},
		{Sample(-0.1939995170074163), Sample(0.0047883087648038)},
		{Sample(0.3632620273820212), Sample(0.2001307008842553)},
		{Sample(-0.4448751969203491), Sample(-0.6473704424734785)},
		{Sample(0.2551141210396727), Sample(1.1593923325957176)},
		{Sample(0.1499693862057322), Sample(-1.2620109115579605)},
		{Sample(-0.4372866880286320), Sample(0.8281877053770407)},
		{Sample(0.4213256427047793), Sample(-0.3041761120506743)},
		{Sample(-0.2389798355108974), Sample(0.0156295110941053)},
		{Sample(0.0766010131073101), Sample(0.0511027850887386)},
		{Sample(-0.0082638847460798), Sample(-0.0222474638250647)}
	}};
	std::array<std::complex<Sample>, order> poles{{
		{Sample(-0.0029404315483115), Sample(0.0099743212663553)},
		{Sample(-0.0110250258972442), Sample(0.0186815012468972)},
		{Sample(-0.0272873895726196), Sample(0.0426377303721218)},
		{Sample(-0.0632167738577728), Sample(0.0996303574527802)},
		{Sample(-0.1416264677446674), Sample(0.2306926204075354)},
		{Sample(-0.3002267381448392), Sample(0.5229622773567568)},
		{Sample(-0.5669258279816275), Sample(1.1323516870351469)},
		{Sample(-0.8568020439851168), Sample(2.2180271277734898)},
		{Sample(-0.9199804423568866), Sample(3.6481293156671435)},
		{Sample(-0.6835018259456233), Sample(4.9048418685534836)},
		{Sample(-0.3866704210179130), Sample(5.6797206005950160)},
		{Sample(-0.1863137878726300), Sample(6.0662730765504884)},
		{Sample(-0.0789373252119298), Sample(6.2378968683383222)},
		{Sample(-0.0214232042637690), Sample(6.3015876132773680)}
	}};
	Sample direct = 0.0;
};

template<typename Sample>
struct HilbertIIR {
	using Complex = std::complex<Sample>;
	static constexpr int order = HilbertIIRCoeffs<Sample>::order;
	
	HilbertIIR(Sample sampleRate=48000, int channels=1, Sample passbandGain=2) {
		HilbertIIRCoeffs<Sample> coeffs;
		
		Sample freqFactor = std::min<Sample>(0.46, 20000/sampleRate);
		direct = coeffs.direct*2*passbandGain*freqFactor;
		for (int i = 0; i < order; ++i) {
			Complex coeff = coeffs.coeffs[i]*freqFactor*passbandGain;
			coeffsR[i] = coeff.real();
			coeffsI[i] = coeff.imag();
			Complex pole = std::exp(coeffs.poles[i]*freqFactor);
			polesR[i] = pole.real();
			polesI[i] = pole.imag();
		}
		states.resize(channels);
		reset();
	}
	
	void reset() {
		for (auto &state : states) {
			for (auto &v : state.real) v = 0;
			for (auto &v : state.imag) v = 0;
		}
	}
	
	Complex operator()(Sample x, int channel=0) {
		// Really we're just doing: state[i] = state[i]*poles[i] + x*coeffs[i]
		// but std::complex is slow without -ffast-math, so we've unwrapped it
		State state = states[channel], newState;
		for (int i = 0; i < order; ++i) {
			newState.real[i] = state.real[i]*polesR[i] - state.imag[i]*polesI[i] + x*coeffsR[i];
		}
		for (int i = 0; i < order; ++i) {
			newState.imag[i] = state.real[i]*polesI[i] + state.imag[i]*polesR[i] + x*coeffsI[i];
		}
		states[channel] = newState;

		Sample resultR = x*direct;
		for (int i = 0; i < order; ++i) {
			resultR += newState.real[i];
		}
		Sample resultI = 0;
		for (int i = 0; i < order; ++i) {
			resultI += newState.imag[i];
		}
		return {resultR, resultI};
	}

	Complex operator()(Complex x, int channel=0) {
		State state = states[channel], newState;
		for (int i = 0; i < order; ++i) {
			newState.real[i] = state.real[i]*polesR[i] - state.imag[i]*polesI[i] + x.real()*coeffsR[i] - x.imag()*coeffsI[i];
		}
		for (int i = 0; i < order; ++i) {
			newState.imag[i] = state.real[i]*polesI[i] + state.imag[i]*polesR[i] + x.real()*coeffsI[i] + x.imag()*coeffsR[i];
		}
		states[channel] = newState;

		Sample resultR = x.real()*direct;
		for (int i = 0; i < order; ++i) {
			resultR += newState.real[i];
		}
		Sample resultI = x.imag()*direct;;
		for (int i = 0; i < order; ++i) {
			resultI += newState.imag[i];
		}
		return {resultR, resultI};
	}
private:
	using Array = std::array<Sample, order>;
	Array coeffsR, coeffsI, polesR, polesI;
	struct State {
		Array real, imag;
	};
	std::vector<State> states;
	Sample direct;
};

}} // namespace
#endif // include guard
