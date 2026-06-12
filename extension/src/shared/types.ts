export type Severity = 'green' | 'yellow' | 'red';

export type ScrapedRO = {
  roNumber: string;
  concern: string;
  vehicle: { year: number; make: string; model: string; vin: string; mileage: number};
  items: { group: string; name: string; note: string; severity: Severity}[]
}