import React from 'react';
import useFormValidation, {
  minimumLength,
  required,
  validEmail,
} from '../useFormValidation.js';

function Login() {
  const {
    errors,
    isValid,
    status,
    handleSubmit,
    handleChange,
    handleBlur,
  } = useFormValidation({
    email: [required('Email'), validEmail],
    password: [required('Password'), minimumLength('Password', 8, false)],
  });

  return (
    <main>
      <h1>Login</h1>
      <form
        noValidate
        onSubmit={handleSubmit}
        onChange={handleChange}
        onBlur={handleBlur}
      >
        <label>
          Email
          <input
            type="email"
            name="email"
            autoComplete="email"
            aria-invalid={Boolean(errors.email)}
            aria-describedby={errors.email ? 'login-email-error' : undefined}
            required
          />
          {errors.email && (
            <span className="field-error" id="login-email-error">
              {errors.email}
            </span>
          )}
        </label>
        <label>
          Password
          <input
            type="password"
            name="password"
            autoComplete="current-password"
            aria-invalid={Boolean(errors.password)}
            aria-describedby={errors.password ? 'login-password-error' : undefined}
            required
          />
          {errors.password && (
            <span className="field-error" id="login-password-error">
              {errors.password}
            </span>
          )}
        </label>
        <button type="submit" disabled={!isValid}>Log in</button>
        <p className="form-status" role="status">{status}</p>
      </form>
    </main>
  );
}

export default Login;
