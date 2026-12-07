# Userminusone's JSFX Extras for hilbertIIR.jsfx

One of the most common uses of hilbert filters is the Frequency Shifter, which works by multiplying the input by a complex sinusoid. This is essentially what [freqshift.jsfx](extras/freqshift.jsfx) does, though there are some things you need to keep in mind to make this work, as outlined below.

## Notes on freqshift.jsfx
As running a frequency shifter in stereo seems like the most likely use case, hilbertIIR.jsfx outputs the imaginary components of the left and right channels in channels 3 and 4. This means freqshift.jsfx assumes you will feed it four channels of input (two for the real components of left/right and two for the imaginary components of left/right)

## Notes on deshift.jsfx
If you want to be able to exactly invert the effect of your frequency shifting later in the chain with [deshift.jsfx](extras/deshift.jsfx), your processing chain will need six channels. The first four are the same as described above, and the additional two channels store the complex conjugate of the complex sinusoid that applies the frequency shifting, such that the multiplication is canceled out.

Note that all instances of freqshift in a chain will modify the complex sinusoid in channels 5/6 such that deshift will perfectly invert the accumulated shift amount from all the frequency shifters. However, this assumes the initial hilbert filter also outputs six channels, as channels 5/6 store the baseline multiplication of 1 (which represents a 0Hz complex sinusoid that doesn't apply any frequency shifting whatsoever)