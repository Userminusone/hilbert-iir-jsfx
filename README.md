# Signalsmith's IIR Hilbert + Userminusone's JSFX port

This is a (short, dependency-free, single-file C++ header) IIR Hilbert filter with an [0BSD License](LICENSE.txt). This fork includes a port for REAPER's JSFX audio scripting environment, including JSFX code generation (and alterations to the filter design) in [design.py](design/design.py). There's also some [extras](extras/EXTRAS.md) in this repo in the form of additional JSFX plugins that utilize a hilbert-transformed signal.

It uses a pre-baked continuous-time filter, which is converted into a discrete-time filter (with an upper cutoff of 20kHz) for a given sample-rate.  This gives it the same phase/amplitude responses at higher sample-rates (as per Signalsmith's API London 2024 talk).

## How to use it:

### Standalone JSFX plugin in REAPER
As a hilbert filter outputs a signal with a real and imaginary component (even if the input is purely real), hilbertIIR.jsfx is designed to output four channels, of which the first two are the real components of the left/right outputs and the last two are the imaginary components of the left/right outputs. In REAPER, where JSFX is supported natively, the Container effect makes it really easy to use plugins that require all four outputs of hilbertIIR.jsfx, as you can set the internal channel count of the Container to four channels while limiting the container to only take two inputs and only give two outputs. This is my personal preferred method of utilizing hilbertIIR.jsfx, as you often won't need to manually configure any plugin's pin connector with this workflow.

Additional note: the JSFX plugin includes an Instance Type parameter which can be set to "Initial" or "Extra", depending on where it is placed in the container's chain. For best results, set the initial instance of hilbertIIR (the one at the very beginning of the container to turn the real input signal into an analytic one) to "Initial", and set all extra instances that appear later to "Extra". The Instance Type simply decides whether the plugin should gain compensate for real inputs and initialize an auxiliary modulation signal that some of the [extra](extras/EXTRAS.md) JSFX plugins rely on.

### JSFX source code for use within other JSFX plugins
hilbertIIR.jsfx is designed such that its source code could be used as a component you can incorporate into any effect that requires an analytic signal, so long as you keep these implementation details in mind:
 - All variables (buffers included) use JSFX's pseudo-namespacing for variable names, so they share the prefix `hilbertIIR.` to minimize the chance of conflicting with other variables in the effect.
 - In terms of buffers, this implementation is designed under the assumption that `freemem` has been initialized to a free memory index, and that there is space after that index to store new buffers, up until `freemem` has been updated to indicate the next free memory index after the hilbertIIR buffers.

### C++ header include for use in C++ based plugins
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
