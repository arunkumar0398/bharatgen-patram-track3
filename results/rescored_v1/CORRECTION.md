# Post-evaluation rescoring

Original predictions and metrics remain in results/holdout_v3. The original scorer discarded flat single-step answers and required integer quantities. This rescoring accepts equivalent flat or nested answers and decimal integer strings for every method. Routes and failures are unchanged. No inference was rerun. Silent errors count accepted answers with an incorrect route or answer, divided by all cases.
