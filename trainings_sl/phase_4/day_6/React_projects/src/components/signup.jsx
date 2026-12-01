import React from 'react';
import useFormValidation, {
  minimumLength,
  required,
  validEmail,
  validMobileNumber,
} from '../useFormValidation.js';

function Signup() {
  const {
    errors,
    isValid,
    status,
    handleSubmit,
    handleChange,
    handleBlur,
  } = useFormValidation({
    name: [required('Name'), minimumLength('Name', 2)],
    mobileNumber: [required('Mobile number'), validMobileNumber],
    email: [required('Email'), validEmail],
    password: [required('Password'), minimumLength('Password', 8, false)],
  });

  return (
    <main>
      <h1>Sign up</h1>
      <form
        noValidate
        onSubmit={handleSubmit}
        onChange={handleChange}
        onBlur={handleBlur}
      >
        <label>
          Name
          <input
            type="text"
            name="name"
            autoComplete="name"
            aria-invalid={Boolean(errors.name)}
            aria-describedby={errors.name ? 'signup-name-error' : undefined}
            required
          />
          {errors.name && (
            <span className="field-error" id="signup-name-error">
              {errors.name}
            </span>
          )}
        </label>
        <label>
          Mobile number
          <input
            type="tel"
            name="mobileNumber"
            autoComplete="tel"
            inputMode="numeric"
            placeholder="10-digit mobile number"
            maxLength={10}
            aria-invalid={Boolean(errors.mobileNumber)}
            aria-describedby={errors.mobileNumber ? 'signup-mobile-error' : undefined}
            required
          />
          {errors.mobileNumber && (
            <span className="field-error" id="signup-mobile-error">
              {errors.mobileNumber}
            </span>
          )}
        </label>
        <label>
          Email
          <input
            type="email"
            name="email"
            autoComplete="email"
            aria-invalid={Boolean(errors.email)}
            aria-describedby={errors.email ? 'signup-email-error' : undefined}
            required
          />
          {errors.email && (
            <span className="field-error" id="signup-email-error">
              {errors.email}
            </span>
          )}
        </label>
        <label>
          Password
          <input
            type="password"
            name="password"
            autoComplete="new-password"
            aria-invalid={Boolean(errors.password)}
            aria-describedby={errors.password ? 'signup-password-error' : undefined}
            required
          />
          {errors.password && (
            <span className="field-error" id="signup-password-error">
              {errors.password}
            </span>
          )}
        </label>
        <button type="submit" disabled={!isValid}>Create account</button>
        <p className="form-status" role="status">{status}</p>
      </form>
    </main>
  );
}

export default Signup;
