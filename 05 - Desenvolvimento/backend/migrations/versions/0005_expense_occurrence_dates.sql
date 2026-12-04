ALTER TABLE expenses ADD COLUMN notes TEXT;

DROP INDEX uq_expense_recurrence_competence;

CREATE UNIQUE INDEX uq_expense_recurrence_due_date
    ON expenses (recurrence_id, due_date)
    WHERE recurrence_id IS NOT NULL AND deleted_at IS NULL;
