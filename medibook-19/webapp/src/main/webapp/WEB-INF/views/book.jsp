<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<h1>Confirm your booking</h1>
<p class="lead">Check the details and the price, then confirm</p>

<section class="card">
  <dl class="summary">
    <dt>Doctor</dt><dd><c:out value="${doctor.name}"/></dd>
    <dt>Specialty</dt><dd><c:out value="${doctor.specialty}"/></dd>
    <dt>Room</dt><dd><c:out value="${doctor.room}"/></dd>
    <dt>Date</dt><dd><c:out value="${slot.slot_date}"/></dd>
    <dt>Time</dt><dd><c:out value="${slot.start_time}"/></dd>
  </dl>

  <h2>Price breakdown</h2>
  <div class="scroll">
    <table>
      <tbody>
        <tr>
          <td>Consultation fee</td>
          <td class="num"><fmt:formatNumber value="${quote.consultation_fee}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td>
        </tr>
        <tr>
          <td>Loyalty discount</td>
          <td class="num">&minus; <fmt:formatNumber value="${quote.loyalty_discount}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td>
        </tr>
        <tr>
          <td>Insurance covered
            <c:choose>
              <c:when test="${not empty quote.insurance_plan}">(<c:out value="${quote.insurance_plan}"/>)</c:when>
              <c:otherwise>(no insurance plan)</c:otherwise>
            </c:choose>
          </td>
          <td class="num">&minus; <fmt:formatNumber value="${quote.insurance_covered}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td>
        </tr>
        <tr>
          <td>Booking fee</td>
          <td class="num"><fmt:formatNumber value="${quote.booking_fee}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td>
        </tr>
        <tr class="total">
          <td>Total to pay</td>
          <td class="num"><fmt:formatNumber value="${quote.total}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td>
        </tr>
      </tbody>
    </table>
  </div>
  <p class="hint">The booking fee is never covered by insurance.</p>

  <form method="post" action="${ctx}/book" onsubmit="this.querySelector('button[type=submit]').disabled = true">
    <input type="hidden" name="doctor_id" value="${doctor.doctor_id}">
    <input type="hidden" name="slot_id" value="${slot.slot_id}">
    <label for="reason">Reason for the visit</label>
    <textarea id="reason" name="reason" rows="3" required maxlength="255"></textarea>
    <p class="hint">Up to 255 characters</p>
    <button class="btn" type="submit">Confirm booking</button>
    <a class="btn secondary" href="${ctx}/slots?doctor_id=${doctor.doctor_id}">Choose another time</a>
  </form>
</section>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>
