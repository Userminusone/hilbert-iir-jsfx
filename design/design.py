"""
Designs a continous-time elliptic filter, shifts the results to make a Hilbert, and writing the results as a C++ struct
"""

import numpy
import scipy
import scipy.signal
import scipy.optimize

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

# Write the results out as a C++ class
print("""template<typename Sample>
struct HilbertIIRCoeffs {
	static constexpr int order = %i;
	std::array<std::complex<Sample>, order> coeffs{{
		%s
	}};
	std::array<std::complex<Sample>, order> poles{{
		%s
	}};
	Sample direct = %s;
};"""%(
	filter_order, # The original repo used astype(str) to interpolate the coefficients and poles,
                # resulting in lack of ability to control significant digits.
	",\n\t\t".join(["{Sample(%.16f), Sample(%.16f)}"%(2*p.real, 2*p.imag) for p in residue_coeffs]),
	",\n\t\t".join(["{Sample(%.16f), Sample(%.16f)}"%(p.real, p.imag) for p in residue_poles]),
	residue_direct[0].real
))

# Additionally write the results out as a block of JSFX code
print("""//////////// BEGINNING OF DESIGN.PY COEFFICIENTS
// make sure freemem is set to whatever free buffer index is available
hilbertIIR.states = freemem;
hilbertIIR.order = %i;
hilbertIIR.bufPos = 0;
loop(hilbertIIR.order * 4,   hilbertIIR.states[hilbertIIR.bufPos] = 0; hilbertIIR.bufPos += 1;   );
hilbertIIR.coeffs = hilbertIIR.states + hilbertIIR.order * 4;
hilbertIIR.poles = hilbertIIR.states + hilbertIIR.order * 6;
freemem = hilbertIIR.states + hilbertIIR.order * 8;

hilbertIIR.bufPos = 0; //// coeffs values
%s
hilbertIIR.bufPos = 0; //// poles values
%s
//////////// END OF DESIGN.PY COEFFICIENTS"""%(
	filter_order,
	"\n".join(["hilbertIIR.coeffs[hilbertIIR.bufPos] = %.16f; hilbertIIR.bufPos += 1; hilbertIIR.coeffs[hilbertIIR.bufPos] = %.16f; hilbertIIR.bufPos += 1;"%(2*p.real, 2*p.imag) for p in residue_coeffs]),
	"\n".join(["hilbertIIR.poles[hilbertIIR.bufPos] = %.16f; hilbertIIR.bufPos += 1; hilbertIIR.poles[hilbertIIR.bufPos] = %.16f; hilbertIIR.bufPos += 1;"%(p.real, p.imag) for p in residue_poles])
))