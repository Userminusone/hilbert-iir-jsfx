"""
Designs a continous-time elliptic filter, shifts the results to make a Hilbert, and writing the results as a C++ struct and a fully functional JSFX plugin
"""

# suppressed warnings because I can't be bothered to configure this repo
# to recognize the venv directory on my end which does include these
# packages, lol
import numpy # pyright: ignore[reportMissingImports]
import scipy # pyright: ignore[reportMissingImports]
import scipy.signal # pyright: ignore[reportMissingImports]
import scipy.optimize # pyright: ignore[reportMissingImports]

# Original Coefficients:
#
# filter_order = 12
# filter_ripple_db = 0.5
# filter_stop_db = 90
# filter_squinch = 0.5
# filter_offset = 0.01
#
# residue_coeffs *= 0.5
# residue_direct *= 2*K
filter_order = 14
filter_ripple_db = 0.25
filter_stop_db = 77
filter_squinch = 0.27
filter_offset = 0.011; # moves the lower cutoff slightly above 0

#------- Create the filter

(filter_z, filter_p, filter_k) = scipy.signal.ellip(filter_order, filter_ripple_db, filter_stop_db, numpy.pi, analog=True, output='zpk')

# Squinch (improves DC transition at the expense of upper band)
filter_z -= numpy.pi*1j
filter_p -= numpy.pi*1j
filter_z /= 1 + filter_z*1j*filter_squinch
filter_p /= 1 + filter_p*1j*filter_squinch
K = (1 + numpy.pi*2*filter_squinch)
filter_z = filter_z*K + numpy.pi*2j + filter_offset*1j
filter_p = filter_p*K + numpy.pi*2j + filter_offset*1j

(filter_b, filter_a) = scipy.signal.zpk2tf(filter_z, filter_p, filter_k)

residue_coeffs, residue_poles, residue_direct = scipy.signal.residue(filter_b, filter_a)
residue_coeffs *= 0.4157
# This fork omits residue_direct to make the implementation slightly simpler,
# as there wasn't much noticeable difference in the plot from doing so
residue_direct *= 0




# Helper variables for C++ output
cpp_coeffs = ",\n\t\t".join([f'{{Sample({2*p.real:.16f}), Sample({2*p.imag:.16f})}}' for p in residue_coeffs])
cpp_poles = ",\n\t\t".join([f'{{Sample({p.real:.16f}), Sample({p.imag:.16f})}}' for p in residue_poles])

# Write the results out as a C++ class
print(f'''template<typename Sample>
struct HilbertIIRCoeffs {{
	static constexpr int order = {filter_order};
	std::array<std::complex<Sample>, order> coeffs{{{{
		{cpp_coeffs}
	}}}};
	std::array<std::complex<Sample>, order> poles{{{{
		{cpp_poles}
	}}}};
	Sample direct = {residue_direct[0].real:.16f};
}};''')



# Helper variables for JSFX output
residue_coeffs_w_idx = list(enumerate(residue_coeffs));
residue_poles_w_idx = list(enumerate(residue_poles));
jsfx_coeffs = "\n".join([f'hilbertIIR.coeffU{idx} = {2*p.real:.16f} * hilbertIIR.freqFactor; hilbertIIR.coeffI{idx} = {2*p.imag:.16f} * hilbertIIR.freqFactor;' for idx, p in residue_coeffs_w_idx])
jsfx_poles = "".join([f'''
hilbertIIR.polenorm = exp({p.real:.16f} * hilbertIIR.freqFactor);
hilbertIIR.poleim = {p.imag:.16f} * hilbertIIR.freqFactor;
hilbertIIR.poleU{idx} = hilbertIIR.polenorm * cos(hilbertIIR.poleim);
hilbertIIR.poleI{idx} = hilbertIIR.polenorm * sin(hilbertIIR.poleim);''' for idx, p in residue_poles_w_idx])
jsfx_states = "\n".join([f'hilbertIIR.state_uL{idx} = 0; hilbertIIR.state_uR{idx} = 0; hilbertIIR.state_iL{idx} = 0; hilbertIIR.state_iR{idx} = 0;' for idx, _ in residue_coeffs_w_idx])
jsfx_filter_impl = "".join([f'''
hilbertIIR.result_uL = hilbertIIR.state_uL{idx} * hilbertIIR.poleU{idx} - hilbertIIR.state_iL{idx} * hilbertIIR.poleI{idx} + hilbertIIR.input_uL * hilbertIIR.coeffU{idx} - hilbertIIR.input_iL * hilbertIIR.coeffI{idx};
hilbertIIR.result_uR = hilbertIIR.state_uR{idx} * hilbertIIR.poleU{idx} - hilbertIIR.state_iR{idx} * hilbertIIR.poleI{idx} + hilbertIIR.input_uR * hilbertIIR.coeffU{idx} - hilbertIIR.input_iR * hilbertIIR.coeffI{idx};
hilbertIIR.result_iL = hilbertIIR.state_uL{idx} * hilbertIIR.poleI{idx} + hilbertIIR.state_iL{idx} * hilbertIIR.poleU{idx} + hilbertIIR.input_uL * hilbertIIR.coeffI{idx} + hilbertIIR.input_iL * hilbertIIR.coeffU{idx};
hilbertIIR.result_iR = hilbertIIR.state_uR{idx} * hilbertIIR.poleI{idx} + hilbertIIR.state_iR{idx} * hilbertIIR.poleU{idx} + hilbertIIR.input_uR * hilbertIIR.coeffI{idx} + hilbertIIR.input_iR * hilbertIIR.coeffU{idx};
spl0 += hilbertIIR.result_uL;hilbertIIR.state_uL{idx} = hilbertIIR.result_uL;
spl1 += hilbertIIR.result_uR;hilbertIIR.state_uR{idx} = hilbertIIR.result_uR;
spl2 += hilbertIIR.result_iL;hilbertIIR.state_iL{idx} = hilbertIIR.result_iL;
spl3 += hilbertIIR.result_iR;hilbertIIR.state_iR{idx} = hilbertIIR.result_iR;''' for idx, _ in residue_coeffs_w_idx])

# Write the results out as a JSFX plugin with the
# loop over each complex 1-pole unrolled, including
# individual variables for each (as this is marginally
# faster than buffer reads/writes in JSFX)
print(f'''desc:hilbert IIR (14th order) (Signalsmith, Userminusone)
// Note: this implementation prefixes all variables with "hilbertIIR." for namespacing
// and refers to the real part of a complex number with the prefix "u" (for "unitary" or "unit")
// to prevent confusion with the use of "r" as shorthand for "right" as in a left/right stereo pair
slider1:instType=0<0, 1, 0{{Initial, Extra}}>Instance Type
// The "deshift" output pins come in handy when the "Frequency Shift" and "Frequency De-Shift" plugins are used

in_pin:left real
in_pin:right real
in_pin:left imag (optional)
in_pin:right imag (optional)
in_pin:deshift real
in_pin:deshift imag
out_pin:left real
out_pin:right real
out_pin:left imag
out_pin:right imag
out_pin:deshift real
out_pin:deshift imag

@init
hilbertIIR.freqFactor = min(0.46, 20000/srate);



{jsfx_coeffs}
{jsfx_poles}

{jsfx_states}



@sample
(instType < 1) ? (
  spl0 *= 2;spl1 *= 2;spl2 *= 2;spl3 *= 2;spl4 = 1;spl5 = 0;
);
hilbertIIR.input_uL = spl0;hilbertIIR.input_uR = spl1;
hilbertIIR.input_iL = spl2;hilbertIIR.input_iR = spl3;
spl0 = 0;spl1 = 0;spl2 = 0;spl3 = 0;
{jsfx_filter_impl}
''')