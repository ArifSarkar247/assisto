// e2e-27-34: Job Hunter apply-by-email + Unseen World money format (app part).
import 'package:assisto/widgets/jobs_apply_email.dart';
import 'package:assisto/widgets/unseen_l10n.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('apply by email: the employer address is read from the job text', () {
    expect(JobsApplyEmail.emailIn('CV pathan: hr@acme-ci.test (deadline 30 Dec)'), 'hr@acme-ci.test');
    expect(JobsApplyEmail.emailIn('no address here'), '');
    expect(JobsApplyEmail.validEmail(' hr@acme.com.bd '), isTrue);
    expect(JobsApplyEmail.validEmail('hr@'), isFalse);
    expect(JobsApplyEmail.validEmail('hr@acme.com extra'), isFalse);
  });

  test('apply by email: mailto keeps spaces and Bangla (no "+" for a space)', () {
    final u = JobsApplyEmail.mailto('hr@acme.test', 'Application for Accountant',
        'Dear Sir,\n\nআমি apply');
    expect(u.toString(), isNot(contains('+')));
    expect(u.scheme, 'mailto');
    expect(u.path, 'hr@acme.test');
    final q = Uri.splitQueryString(u.query);
    expect(q['subject'], 'Application for Accountant');
    expect(q['body'], 'Dear Sir,\n\nআমি apply');
  });

  test('unseen world: taka with thousands separators, Bangla digits', () {
    expect(uwMoney(4000, false), '4,000');
    expect(uwMoney(125000, false), '125,000');
    expect(uwMoney(700, false), '700');
    expect(uwMoney(7000, true), '৭,০০০');
  });
}
