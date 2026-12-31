# Reflection

The most consequential failures came from how evidence crossed the model–code boundary. On the first live comparison, both prompts scored 27 of 30 leads correctly and found four of six Hot leads. The model extracted “20 days” where the rule expected “within 20 days”. It also returned “pending” in a budget field, which originally earned two points. Updating the rules corrected both decisions. The chatbot enquiry also exposed an omitted deadline. Recovering a deadline directly attached to the named project brought the final v2 evidence replay to 30 correct routes and six of six Hot leads.

V2 produced 196 exact field matches out of 210 and avoided the extraction fallback seen with v1. Its live run averaged 6.60 seconds per lead on the local machine with zero API charges. Those timings include local contention. Electricity and hardware are outside the estimate. Six true Hot leads make each miss worth roughly 17 percentage points of recall. These results describe this synthetic dataset.

Next I would ask reviewers to label a held-out set of ambiguous, negated and multilingual enquiries, then calibrate confidence against their decisions. For a pilot I would move inference out of the write transaction, connect a real calendar and delivery worker, and measure consultation attendance as well as qualification accuracy.
