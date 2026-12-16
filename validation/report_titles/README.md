# Report title evidence

One file per non-VA demo report in `scripts/demo_deploy/usecases/`. Each lists the report's pages and
titled charts, the DAX query that returns what the chart plots, and the first rows it returned from the
deployed semantic model. Use it to check that a title such as "High Limit has the highest net win" is
true for the data in the demo.

- All of the data is synthetic, apart from the facility list in `veteran-access-explorer`, which comes
  from a supplied CSV. The findings describe the demo, not real companies, agencies or places.
- Titles stay neutral where the leader is within about 5% of the runner-up, or where a finding would
  rank a real company, program, payer or place.
- Decomposition trees, tables and slicers have no query here, because they carry no finding.
- The values hold for the data that was deployed on the date in each file. After a full
  `deploy <id>`, which regenerates the data, check the titles again.
