# Signalsmith's IIR Hilbert + Userminusone's JSFX port

This is a (short, dependency-free, single-file C++ header) IIR Hilbert filter with an [0BSD License](LICENSE.txt). This fork includes a port for REAPER's JSFX audio scripting environment, including JSFX code generation (and alterations to the filter design) in [design.py](design/design.py). There's also some [extras](EXTRAS.md) in this repo in the form of additional JSFX plugins that utilize a hilbert-transformed signal.

It uses a pre-baked continuous-time filter, which is converted into a discrete-time filter (with an upper cutoff of 20kHz) for a given sample-rate.  This gives it the same phase/amplitude responses at higher sample-rates (as per Signalsmith's API London 2024 talk).

## How to use it:

While the provided JSFX implementation works as a standalone effect (so long as you manage REAPER's channel routing to include the real and imaginary components of the left and right channels), it also serves as a component you can incorporate into any effect that requires an analytic signal, so long as you keep these implementation details in mind:
 - All variables (buffers included) use JSFX's pseudo-namespacing for variable names, so they share the prefix `hilbertIIR.` to minimize the chance of conflicting with other variables in the effect.
 - In terms of buffers, this implementation is designed under the assumption that `hilbertIIR.states` has been initialized to a free memory index, and that all memory after that index is free to use right up to the index of `freemem`, which is set to the first free index after the memory indices in use by the hilbertIIR buffers upon initialization.


The C++ usage guide as described in the original repo is as follows:

```cpp
#include "hilbert.h"
using HilbertIIR = signalsmith::hilbert::HilbertIIR<float>;
```

Single-channel:

```cpp
HilbertIIR hilbert(48000); // 48kHz

float in = /*...*/;
std::complex<float> out = hilbert(in);
```

Multi-channel:

```cpp
HilbertIIR hilbert(44100, 2); // 44.1kHz stereo

float in0 = /*...*/, in1 = /*...*/;
std::complex<float> out0 = hilbert(in0, 0);
std::complex<float> out1 = hilbert(in1, 1);
```

Reset the state to 0:

```cpp
hilbert.reset();
```

The constructor has an optional third `passbandGain` argument.  This defaults to `2` to compensate for the negative frequencies being removed, and means the volume will match if you just use `complex.real()`. 

## Response

Here's the impulse/spectrum when running at 44.1kHz:

<img src="design/plots/plot-44100@2x.png" width="472" height="422">

Here's the impulse/spectrum when running at 96kHz:

<img src="design/plots/plot-96000@2x.png" width="472" height="422">

The passband ripple is 0.25dB.

### Filter design / IIT

A continuous-time filter is designed in Python / SciPy (`design/design.py`).  It's [rephrased as](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.residue.html) the sum of parallel complex 1-pole filters, and printed as C++ code. I (Userminusone) use Python's virtual environment system to run the filter design code, hence the addition of design/venv in [.gitignore](.gitignore).

The C++ code (`hilbert.h`) then converts this to a discrete-time filter using the [Impulse Invariant Transform](https://en.wikipedia.org/wiki/Impulse_invariance#Effect_on_poles_in_system_function), so we now have the sum of parallel *discrete-time* complex 1-pole filters.  This is what we use to compute the result.

### Plots

The code in `design/main.cpp` generates SVG plots of the impulse/spectrum, so if you change the filter design you can see the results.

## License / modifications

The license is [0BSD](LICENSE.txt), which lets you use/modify/redistribute the code for any purpose ("public domain equivalent").  If you need anything else in terms of DSP or Signalsmith's original talk/repo, get in touch with Signalsmith. If you need something with regards to the JSFX port, feel free to reach out to me (Userminusone/Joseph Sheasby).

If you redesign the filter coefficients, please add that clearly to any docs/description so that users know what to expect.

If you translate this code into any other programming language (which would be awesome!), send us a message/email so we can add a link here.
