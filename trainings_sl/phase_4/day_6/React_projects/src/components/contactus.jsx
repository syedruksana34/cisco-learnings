import React from 'react';
import useFormValidation, {
  minimumLength,
  required,
  validEmail,
  validMobileNumber,
} from '../useFormValidation.js';

function ContactUs() {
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
    message: [required('Message'), minimumLength('Message', 10)],
  });

  return (
    <main>
      <h1>Contact us</h1>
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
            aria-describedby={errors.name ? 'contact-name-error' : undefined}
            required
          />
          {errors.name && (
            <span className="field-error" id="contact-name-error">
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
            aria-describedby={errors.mobileNumber ? 'contact-mobile-error' : undefined}
            required
          />
          {errors.mobileNumber && (
            <span className="field-error" id="contact-mobile-error">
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
            aria-describedby={errors.email ? 'contact-email-error' : undefined}
            required
          />
          {errors.email && (
            <span className="field-error" id="contact-email-error">
              {errors.email}
            </span>
          )}
        </label>
        <label>
          Message
          <textarea
            name="message"
            rows="5"
            aria-invalid={Boolean(errors.message)}
            aria-describedby={errors.message ? 'contact-message-error' : undefined}
            required
          />
          {errors.message && (
            <span className="field-error" id="contact-message-error">
              {errors.message}
            </span>
          )}
        </label>
        <button type="submit" disabled={!isValid}>Send message</button>
        <p className="form-status" role="status">{status}</p>
      </form>
    </main>
  );
}

export default ContactUs;
