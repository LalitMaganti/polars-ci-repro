import sys,re
src,dst,name=sys.argv[1:4]
s=open(src).read()
head,rest=s.split("\nconcurrency:",1)
rest=rest.split("\nenv:",1)[1]
on=f"""name: {name}

on:
  workflow_dispatch:
    inputs:
      sha:
        description: pola-rs/polars commit (full sha)
        type: string
        required: true
      save-cache:
        type: boolean
        default: false
      polars-iceberg-version:
        type: string
      polars-database-version:
        type: string
"""
s=on+"\nenv:"+rest
s=s.replace("""      - uses: actions/checkout@v7
        with:
          ref: ${{ inputs.sha }}""","""      - uses: actions/checkout@v7
        with:
          repository: pola-rs/polars
          ref: ${{ inputs.sha }}""")
s=s.replace("save-if: ${{ github.event_name == 'push' }}","save-if: ${{ inputs.save-cache }}")
# drop windows from matrices
s=s.replace("""          - os: windows-latest
            python-version: '3.14'
            ideal_morsel_size: 100000
            variant: null
""","")
# never run windows / release / draft jobs; cache job runs only when save-cache
s=re.sub(r"(\n  test-python-(windows|release|draft):\n    if: )\$\{\{.*?\}\}", r"\1${{ false }}", s)
s=re.sub(r"(\n  test-python-cache:\n    if: )\$\{\{.*?\}\}", r"\1${{ inputs.save-cache }}", s)
s=s.replace("os: [ubuntu-latest, windows-latest]","os: [ubuntu-latest]")
# test jobs and build job don't run in save-cache mode
s=s.replace("if: ${{ !github.event.pull_request.draft && github.event_name != 'push' }}","if: ${{ !inputs.save-cache }}")
s=s.replace("  build-python-linux:\n    if: ${{ github.event_name != 'push' }}","  build-python-linux:\n    if: ${{ !inputs.save-cache }}")
# PREBUILT expression: event never push here
s=s.replace("PREBUILT_WHEELS: ${{ matrix.os == 'ubuntu-latest' && github.event_name != 'push' }}","PREBUILT_WHEELS: ${{ matrix.os == 'ubuntu-latest' && !inputs.save-cache }}")
# runner hardware line after checkout in shared steps
s=s.replace("""      - name: Free some disk space (remove unused packages)
        uses: jlumbroso/free-disk-space@v1.3.1
        if: ${{ runner.os == 'Linux' }}""","""      - name: Runner hardware
        run: nproc; lscpu | grep 'Model name'

      - name: Free some disk space (remove unused packages)
        uses: jlumbroso/free-disk-space@v1.3.1
        if: ${{ runner.os == 'Linux' }}""")
s=s.replace("github.event_name != 'push' &&","inputs.save-cache == false &&")
s=s.replace("github.event_name == 'pull_request' && matrix.python","true && matrix.python")
open(dst,'w').write(s)
