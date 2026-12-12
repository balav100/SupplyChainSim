export type Supplier={name:string;risk_group:string;capacity:number;lead_days:number;unit_cost:number};
export type Scenario={
  sku:string;initial_stock:number;horizon:number;disruption_start:number;disruption_days:number;uplift_percent:number;
  budget:number;suppliers:Supplier[];
};
export type Sample={scenario:Scenario;skus:Record<string,string>;history:Record<string,string|number>[]};
export type Day={day:number;stock:number;demand:number;served:number;delivered:number;shortage:number;orders:{supplier:number;quantity:number}[]};
export type Policy={
  policy:string;mean_shortage:number;p90_shortage:number;mean_fill:number;mean_cost:number;max_cost:number;
  representative:{steps:Day[];total_orders:number[];cost_cents:number};
};
export type Result={
  recommendation:string;evaluation:{model_mae:number;seasonal_mae:number;validation_days:number};
  risk:{risk_group:string;suppliers:string[];available_backup_capacity:number};
  alternatives:Policy[];forecast:number[];trace:{stage:string;detail:string}[];
};
export const whole=new Intl.NumberFormat('en-GB',{maximumFractionDigits:0});
export const percent=new Intl.NumberFormat('en-GB',{style:'percent',maximumFractionDigits:1});
export async function call<T>(path:string, input?:Scenario):Promise<T> {
  const config=input ? {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(input)} : {};
  const response=await fetch('/api/'+path,{...config,signal:AbortSignal.timeout(20_000)});
  const data=await response.json();
  if(!response.ok)throw new Error(typeof data.detail==='string' ? data.detail : data.detail?.[0]?.msg ?? `HTTP ${response.status}`);
  return data as T;
}
