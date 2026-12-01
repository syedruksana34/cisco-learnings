import { useState } from 'react';

export const required = (label) => (value) =>
  value.trim() ? '' : `${label} is required.`;

export const minimumLength = (label, length, trim = true) => (value) =>
  (trim ? value.trim() : value).length >= length
    ? ''
    : `${label} must be at least ${length} characters.`;

export const validEmail = (value) =>
  /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)
    ? ''
    : 'Enter a valid email address.';

export const validMobileNumber = (value) =>
  /^\d{10}$/.test(value) ? '' : 'Enter a 10-digit mobile number.';

export default function useFormValidation(rules) {
  const [errors, setErrors] = useState({});
  const [touched, setTouched] = useState({});
  const [isValid, setIsValid] = useState(false);
  const [status, setStatus] = useState('');

  const validate = (form) => {
    const values = new FormData(form);
    return Object.fromEntries(
      Object.entries(rules)
        .map(([name, validators]) => {
          const value = String(values.get(name) ?? '');
          const error = validators
            .map((validator) => validator(value))
            .find(Boolean);
          return [name, error];
        })
        .filter(([, error]) => error),
    );
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    const nextErrors = validate(event.currentTarget);
    setErrors(nextErrors);
    setIsValid(Object.keys(nextErrors).length === 0);
    setStatus(
      Object.keys(nextErrors).length === 0 ? 'All fields are valid.' : '',
    );
  };

  const handleChange = (event) => {
    const formErrors = validate(event.currentTarget);
    setIsValid(Object.keys(formErrors).length === 0);
    setStatus('');
    setErrors((currentErrors) => {
      const nextErrors = { ...currentErrors };
      Object.keys(rules).forEach((name) => {
        if (touched[name]) {
          if (formErrors[name]) {
            nextErrors[name] = formErrors[name];
          } else {
            delete nextErrors[name];
          }
        }
      });
      return nextErrors;
    });
  };

  const handleBlur = (event) => {
    const { name } = event.target;
    if (!Object.hasOwn(rules, name)) {
      return;
    }

    const formErrors = validate(event.currentTarget);
    setTouched((currentTouched) => ({ ...currentTouched, [name]: true }));
    setErrors((currentErrors) => {
      const nextErrors = { ...currentErrors };
      if (formErrors[name]) {
        nextErrors[name] = formErrors[name];
      } else {
        delete nextErrors[name];
      }
      return nextErrors;
    });
  };

  return { errors, isValid, status, handleSubmit, handleChange, handleBlur };
}
