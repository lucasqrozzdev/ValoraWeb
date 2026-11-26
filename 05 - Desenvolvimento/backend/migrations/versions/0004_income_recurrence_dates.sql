DROP INDEX uq_income_recurrence_competence;

CREATE UNIQUE INDEX uq_income_recurrence_occurrence
    ON incomes (recurrence_id, expected_date);
