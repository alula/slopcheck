# slopcheck

A small tool to check for unusual characters within a code repository.

### Why?

I've made this out of curiosity, when I noticed how much em-dashes and other weird characters are present in codebases after letting AI agents touch them.

Interesingly, this appears to be a pretty reliable indicator of code that was touched by AI tools, and I wanted to see how prevalent it is in the wild - I've noticed that in every codebase I've personally co-authored with AI, I eventually found at least a few em-dashes in comments or strings.

### Install

Build standalone executables:

```sh
python3 pack.py --out dist
```

Then copy or symlink `dist/slopcheck` into your `bin` directory, for example:

```sh
cp dist/slopcheck ~/.local/bin/slopcheck
chmod +x ~/.local/bin/slopcheck
```

On Windows, use the generated executable from `dist/` and add that directory to `PATH` or place the file somewhere already on `PATH`.

### Transparency

This tool was vibe coded with GPT-5.4 mini. Interesingly enough when asked to write *this* tool, it didn't emit any unnecessary comments or unusual characters 🤨