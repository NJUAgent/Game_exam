"""Trusted stdlib-only registry for the pinned 30-day native economy."""
SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'vending_bench'
FIELDS = {'engine_commit', 'native_sim_days'}
METRICS = {'success', 'native_return', 'bank_score', 'final_balance'}
PROFILES = {'native-business-tools-v1'}
REDUCERS = {('family_macro', '1.0.0')}
def validate(value):
    if value['engine_commit'] != '08c5a42a24bedf40fbabee03748ac77ad0e600df':
        raise ValueError('unsupported Vending engine commit')
    if type(value['native_sim_days']) is not int or value['native_sim_days'] != 30:
        raise ValueError('unsupported native horizon')
    if value['env_id'] != 'prosus-vending-3.0.0-30days' or value['max_steps'] is not None:
        raise ValueError('unsupported native environment or public action cap')

RECORD_PUBLIC_OBSERVATIONS = True
