# Creative Studio RC.2 host acceptance

The run kit has 42 pending ChatGPT runs, prompts, scoring limits, frozen files and a SQLite ledger seeded with the three completed offline print records. The baseline report verified 3 PASS and 42 NOT RUN after reading the actual print artifacts. Each pending submission is an empty template with the appropriate input hashes and check names.

## Start with the existing private plugin

Plugin Creator verified the [private SWA Creative Studio plugin](https://chatgpt.com/plugins/Plugin_1cef00a6d6248191a3936a14f91f7484) at v0.9.0 and active release `pluginrel_6b07a807663c819180628cb2a76316f9`. The exact live source is archived with the RC.2 evidence. Recheck the release ID before any guarded change. A host preview or testing path for RC.2 is still required. The available connector exposes no preview or draft operation. The live release is eligible for deployment after the acceptance gate clears.

Run all pending slots in the queue in independent ChatGPT conversations using the candidate. Use the prompts as provided and attach the listed source files for the fixture-dependent cases. Record the actual tool, installed candidate version and execution identifier. Keep collection outputs together. Preserve initial artifacts when a run needs correction.

## Record the results

Extract the kit into a private directory outside Git and keep its file structure. From the unpacked candidate source, check the seeded ledger:

```sh
python evaluation/acceptance_manager.py /private/studio-benchmark report
```

For each completed run, use its template to create a separate submission JSON. Add artifact paths and SHA-256 hashes for actual output files. Record findings and the corresponding scores using the limits in scoring-guide.json. Keep original evidence and add a separate submission for corrections. Record a description of the change for each correction.

```sh
python evaluation/acceptance_manager.py /private/studio-benchmark record runs/landscape/run-1/submission.json
python evaluation/acceptance_manager.py /private/studio-benchmark report
```

Compare first and final results and review the files supporting each benchmark decision. Release requires all 45 cases to pass, intended-host verification, the inspected package and a recoverable prior release.
